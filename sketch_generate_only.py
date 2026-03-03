"""
Sketch to Face Generation (Step 1 Only - No InsightFace Required)
This version generates photorealistic faces from sketches WITHOUT needing face matching.
Run this NOW while you install C++ Build Tools for the full pipeline.
"""

import os
import torch
import argparse
from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt

from diffusers import (
    StableDiffusionControlNetPipeline,
    StableDiffusionImg2ImgPipeline,
    ControlNetModel,
    UniPCMultistepScheduler
)
from controlnet_aux import LineartDetector

# ============================================================================
#  GPU CHECK
# ============================================================================

def check_gpu():
    """Check GPU availability"""
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1e9
        print(f"✅ GPU: {gpu_name} ({gpu_mem:.1f} GB)")
        return True
    else:
        print("⚠️  NO GPU - Running on CPU (will be VERY slow)")
        return False

# ============================================================================
#  PREPROCESSING
# ============================================================================

def preprocess_sketch(image_path, lineart_processor, target_size=512):
    """Preprocess sketch for ControlNet"""
    img = Image.open(image_path).convert("RGB")
    
    # Resize
    w, h = img.size
    scale = target_size / max(h, w)
    new_w, new_h = int(w * scale), int(h * scale)
    img_resized = img.resize((new_w, new_h), Image.LANCZOS)
    
    # Pad to square
    canvas = Image.new("RGB", (target_size, target_size), (255, 255, 255))
    x_off = (target_size - new_w) // 2
    y_off = (target_size - new_h) // 2
    canvas.paste(img_resized, (x_off, y_off))
    
    # Extract lineart
    lineart_image = lineart_processor(canvas)
    return lineart_image

# ============================================================================
#  GENERATION
# ============================================================================

def generate_faces(sketch_image, sd_pipe, num_images=4, seed=42, gender="male"):
    """Generate faces from sketch"""
    opposite = "female" if gender == "male" else "male"
    
    prompt = (
        f"photorealistic face portrait of a {gender} person, "
        f"{gender} facial structure, detailed facial features, "
        "clear skin texture, high quality, sharp focus, "
        "studio lighting, ID photo style, neutral expression"
    )
    
    negative_prompt = (
        f"{opposite}, {opposite} features, blurry, distorted, "
        "deformed, low quality, cartoon, anime, painting, drawing"
    )
    
    images = []
    for i in range(num_images):
        generator = torch.Generator(device="cpu").manual_seed(seed + i)
        print(f"  Generating face {i+1}/{num_images}...")
        result = sd_pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=sketch_image,
            num_inference_steps=30,
            guidance_scale=9.0,
            controlnet_conditioning_scale=0.9,
            generator=generator
        ).images[0]
        images.append(result)
    
    return images

def refine_with_img2img(images, img2img_pipe, strength=0.35, seed=42):
    """Refine faces with img2img"""
    prompt = "photorealistic face portrait, detailed skin texture, natural lighting, high quality, sharp focus, 8k uhd"
    negative_prompt = "blurry, distorted, deformed, cartoon, anime, painting, drawing, sketch, low quality, bad anatomy"
    
    refined = []
    for i, img in enumerate(images):
        generator = torch.Generator(device="cpu").manual_seed(seed + i)
        print(f"  Refining face {i+1}/{len(images)}...")
        result = img2img_pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=img,
            strength=strength,
            num_inference_steps=30,
            guidance_scale=7.5,
            generator=generator
        ).images[0]
        refined.append(result)
    
    return refined

# ============================================================================
#  MAIN
# ============================================================================

def main():
    parser = argparse.ArgumentParser(description="Generate faces from sketch (no face matching)")
    parser.add_argument('--sketch', required=True, help='Path to sketch image')
    parser.add_argument('--output', default='generated_faces/', help='Output directory')
    parser.add_argument('--gender', default='male', choices=['male', 'female'])
    parser.add_argument('--num-variations', type=int, default=4)
    parser.add_argument('--seed', type=int, default=42)
    
    args = parser.parse_args()
    
    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    print("\n" + "="*70)
    print("  SKETCH TO FACE GENERATION (Step 1 Only)")
    print("="*70 + "\n")
    
    # Check GPU
    has_gpu = check_gpu()
    dtype = torch.float16 if has_gpu else torch.float32
    
    # Load models
    print("\n[1/4] Loading ControlNet Lineart model...")
    controlnet = ControlNetModel.from_pretrained(
        "ControlNet-1-1-preview/control_v11p_sd15_lineart",
        torch_dtype=dtype
    )
    
    print("[2/4] Loading Stable Diffusion 1.5 + ControlNet...")
    sd_pipe = StableDiffusionControlNetPipeline.from_pretrained(
        "runwayml/stable-diffusion-v1-5",
        controlnet=controlnet,
        safety_checker=None,
        torch_dtype=dtype
    )
    sd_pipe.scheduler = UniPCMultistepScheduler.from_config(sd_pipe.scheduler.config)
    if has_gpu:
        sd_pipe.enable_model_cpu_offload()
    sd_pipe.enable_attention_slicing()
    
    print("[3/4] Loading img2img refinement pipeline...")
    img2img_pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
        "runwayml/stable-diffusion-v1-5",
        safety_checker=None,
        torch_dtype=dtype
    )
    img2img_pipe.scheduler = UniPCMultistepScheduler.from_config(img2img_pipe.scheduler.config)
    if has_gpu:
        img2img_pipe.enable_model_cpu_offload()  
    img2img_pipe.enable_attention_slicing()
    
    print("[4/4] Loading Lineart preprocessor...")
    lineart_processor = LineartDetector.from_pretrained("lllyasviel/Annotators")
    
    print("\n✅ All models loaded!")
    
    # Preprocess sketch
    print(f"\n📸 Preprocessing sketch: {args.sketch}")
    processed_sketch = preprocess_sketch(args.sketch, lineart_processor)
    processed_path = output_dir / "preprocessed_sketch.png"
    processed_sketch.save(processed_path)
    print(f"   Saved to: {processed_path}")
    
    # Generate faces
    print(f"\n🎨 Generating {args.num_variations} faces (gender: {args.gender})...")
    est_time = args.num_variations * (60 if has_gpu else 600)
    print(f"   Estimated time: ~{est_time//60} minutes")
    
    faces_raw = generate_faces(
        sketch_image=processed_sketch,
        sd_pipe=sd_pipe,
        num_images=args.num_variations,
        gender=args.gender,
        seed=args.seed
    )
    
    # Refine faces
    print("\n✨ Refining with img2img...")
    faces_refined = refine_with_img2img(faces_raw, img2img_pipe, strength=0.35, seed=args.seed)
    
    # Save all faces
    print("\n💾 Saving generated faces...")
    for i, (raw, refined) in enumerate(zip(faces_raw, faces_refined)):
        raw.save(output_dir / f"face_{i+1}_raw.jpg")
        refined.save(output_dir / f"face_{i+1}_refined.jpg")
        print(f"   ✅ face_{i+1}_refined.jpg")
    
    # Create comparison
    fig, axes = plt.subplots(2, args.num_variations, figsize=(5*args.num_variations, 10))
    if args.num_variations == 1:
        axes = axes.reshape(2, 1)
    for i in range(args.num_variations):
        axes[0, i].imshow(faces_raw[i])
        axes[0, i].set_title(f"ControlNet #{i+1}", fontweight='bold')
        axes[0, i].axis('off')
        axes[1, i].imshow(faces_refined[i])
        axes[1, i].set_title(f"Refined #{i+1}", fontweight='bold')
        axes[1, i].axis('off')
    plt.suptitle("Generated Faces: Raw vs Refined", fontsize=16, fontweight='bold')
    plt.tight_layout()
    plt.savefig(output_dir / "comparison.png", dpi=150, bbox_inches='tight')
    
    print("\n" + "="*70)
    print(f"  ✅ GENERATION COMPLETE!")
    print(f"  📂 Output: {output_dir}")
    print(f"  📊 Generated: {args.num_variations} faces")
    print("="*70)
    print("\n📝 Next Steps:")
    print("  1. To use face matching, install InsightFace:")
    print("     - Download C++ Build Tools: https://aka.ms/vs/17/release/vs_BuildTools.exe")
    print("     - Install with 'Desktop development with C++' option")
    print("     - Run: pip install insightface")
    print("  2. Then use sketch_local.py for full pipeline")

if __name__ == "__main__":
    main()
