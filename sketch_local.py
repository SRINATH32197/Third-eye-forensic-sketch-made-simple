#!/usr/bin/env python3
"""
ID-DiffSketch: Sketch-to-Face Generation Pipeline (Local Version)
Refactored from Google Colab for local Windows execution

Usage:
  1. Generate faces from sketch:
     python sketch_local.py generate --sketch input/sketch.jpg --gender male --output generated_faces/
  
  2. Build database:
     python sketch_local.py build-db --photos database/images/ --index database/index/
  
  3. Match faces:
     python sketch_local.py match --query generated_faces/face_1.jpg --database database/index/ --top-k 5
"""

import os
import cv2
import json
import faiss
import pickle
import argparse
import numpy as np
import torch
from pathlib import Path
from PIL import Image
import matplotlib
matplotlib.use('Agg')  # Non-interactive backend for saving plots
import matplotlib.pyplot as plt
from insightface.app import FaceAnalysis
from diffusers import (
    StableDiffusionControlNetPipeline,
    StableDiffusionImg2ImgPipeline,
    ControlNetModel,
    UniPCMultistepScheduler,
    DPMSolverMultistepScheduler,
)
from controlnet_aux import LineartDetector
from collections import defaultdict

# ============================================================================
#  GLOBAL CONFIGURATION
# ============================================================================

EMBEDDING_DIM = 512
DEFAULT_SEED = 42

# ============================================================================
#  HELPER FUNCTIONS
# ============================================================================

def check_gpu():
    """Check GPU availability and print device info"""
    if torch.cuda.is_available():
        gpu_name = torch.cuda.get_device_name(0)
        gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1e9
        print(f"✅ GPU: {gpu_name} ({gpu_mem:.1f} GB)")
        return True
    else:
        print("⚠️  No GPU detected. Pipeline will run on CPU (VERY SLOW)")
        print("   Expect 10-20 minutes per generated face.")
        return False


def extract_face_embedding(image, face_model):
    """
    Extract 512-dim face embedding using ArcFace.
    Returns normalized embedding vector or None if no face detected.
    """
    if isinstance(image, Image.Image):
        img_array = np.array(image)
    else:
        img_array = image

    img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)
    faces = face_model.get(img_bgr)

    if len(faces) == 0:
        return None

    # Pick largest face
    face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
    embedding = face.embedding

    # L2 normalize (required for cosine similarity in FAISS)
    embedding = embedding / np.linalg.norm(embedding)
    return embedding.astype('float32')


def enhance_sketch(img: Image.Image) -> Image.Image:
    """
    Improve sketch quality before ControlNet:
    - Adaptive contrast stretch (5th-95th percentile)
    - Mild unsharp mask to sharpen lines
    Cleaner lines → more faithful face structure in generation.
    """
    from PIL import ImageFilter
    gray = img.convert("L")
    gray_arr = np.array(gray, dtype=np.float32)
    p5, p95 = np.percentile(gray_arr, 5), np.percentile(gray_arr, 95)
    span = max(p95 - p5, 1.0)
    stretched = np.clip((gray_arr - p5) / span * 255.0, 0, 255).astype(np.uint8)
    enhanced = Image.fromarray(stretched).convert("RGB")
    sharpened = enhanced.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=3))
    return sharpened


def preprocess_sketch(image_path, lineart_processor, target_size=512):
    """
    Improved sketch preprocessing:
    1. Enhance contrast + sharpen
    2. Resize with aspect-ratio preservation + center-pad
    3. Extract clean lineart
    """
    img = Image.open(image_path).convert("RGB")

    # ── IMPROVEMENT: enhance before resizing ──
    img = enhance_sketch(img)

    w, h = img.size
    scale = target_size / max(h, w)
    new_w, new_h = int(w * scale), int(h * scale)
    img_resized = img.resize((new_w, new_h), Image.LANCZOS)

    canvas = Image.new("RGB", (target_size, target_size), (255, 255, 255))
    x_off = (target_size - new_w) // 2
    y_off = (target_size - new_h) // 2
    canvas.paste(img_resized, (x_off, y_off))

    lineart_image = lineart_processor(canvas)
    return lineart_image


def generate_faces(sketch_image, sd_pipe, num_images=6, seed=42,
                   gender="male", prompt=None, negative_prompt=None,
                   num_steps=40, guidance_scale=9.0, controlnet_scale=1.3):
    """
    Generate photorealistic faces from preprocessed sketch using ControlNet Lineart.

    KEY ACCURACY IMPROVEMENTS:
      - num_steps: 40 (was 30) — more refinement
      - guidance_scale: 9.0 (was 7.5-9) — consistent
      - controlnet_scale: 1.3 (was 0.9) — stricter sketch adherence
      - seeds spread wider apart (×7) for diversity
      - Identity-focused forensic prompt
    """
    opposite = "female" if gender == "male" else "male"
    age_range = "young adult" if gender == "male" else "young adult woman"

    if prompt is None:
        prompt = (
            f"photorealistic portrait of a {age_range} {gender} person, "
            "indian person, real skin texture, distinct facial features, "
            "accurate facial structure, identity photo, passport style, "
            "frontal face, professional studio lighting, 8k uhd, hyperrealistic, "
            "sharp focus, clear face details, neutral expression"
        )
    if negative_prompt is None:
        negative_prompt = (
            f"{opposite}, {opposite} features, "
            "blurry, distorted, deformed, low quality, cartoon, anime, "
            "painting, drawing, sketch, watermark, text, logo, "
            "multiple faces, extra fingers, bad anatomy, mutation, "
            "celebrity likeness, heavy filter, oversaturated"
        )

    images = []
    # Use diverse seeds spaced 7 apart
    seeds = [seed + i * 7 for i in range(num_images)]
    for i, s in enumerate(seeds):
        generator = torch.Generator(device="cpu").manual_seed(s)
        print(f"  Generating face {i+1}/{num_images} (seed={s})...")
        result = sd_pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=sketch_image,
            num_inference_steps=num_steps,
            guidance_scale=guidance_scale,
            controlnet_conditioning_scale=controlnet_scale,
            generator=generator
        ).images[0]
        images.append(result)

    return images


def refine_with_img2img(images, img2img_pipe, strength=0.20,
                        prompt=None, negative_prompt=None, seed=42):
    """
    Refine ControlNet outputs using img2img for enhanced photorealism.

    KEY IMPROVEMENT:
      - strength: 0.20 (was 0.35) — much lower to preserve facial identity.
        Higher strength = more photorealistic but LOSES facial structure.
        At 0.35 the face no longer looks like the sketch subject.
    """
    if prompt is None:
        prompt = (
            "photorealistic face portrait, detailed skin texture, "
            "natural lighting, high quality, sharp focus, 8k uhd, "
            "identity-preserving, accurate facial features"
        )
    if negative_prompt is None:
        negative_prompt = (
            "blurry, distorted, deformed, cartoon, anime, painting, "
            "drawing, sketch, low quality, bad anatomy, mutation"
        )

    refined = []
    seeds = [seed + i * 7 for i in range(len(images))]
    for i, img in enumerate(images):
        generator = torch.Generator(device="cpu").manual_seed(seeds[i])
        print(f"  Refining face {i+1}/{len(images)} (strength={strength})...")
        result = img2img_pipe(
            prompt=prompt,
            negative_prompt=negative_prompt,
            image=img,
            strength=strength,
            num_inference_steps=40,
            guidance_scale=9.0,
            generator=generator
        ).images[0]
        refined.append(result)

    return refined


# ============================================================================
#  COMMAND: GENERATE FACES FROM SKETCH
# ============================================================================

def cmd_generate(args):
    """Pipeline 1: Generate photorealistic faces from sketch"""
    
    print("\n" + "="*70)
    print("  PIPELINE 1: Sketch → Photorealistic Faces")
    print("="*70)
    
    # Check GPU
    has_gpu = check_gpu()
    
    # Create output directory
    output_dir = Path(args.output)
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # Load models
    print("\n[1/4] Loading ControlNet Lineart model...")
    controlnet = ControlNetModel.from_pretrained(
        "ControlNet-1-1-preview/control_v11p_sd15_lineart",
        torch_dtype=torch.float16 if has_gpu else torch.float32
    )
    
    print("[2/4] Loading Stable Diffusion 1.5 + ControlNet pipeline...")
    sd_pipe = StableDiffusionControlNetPipeline.from_pretrained(
        "runwayml/stable-diffusion-v1-5",
        controlnet=controlnet,
        safety_checker=None,
        torch_dtype=torch.float16 if has_gpu else torch.float32
    )
    # DPMSolverMultistep + Karras sigmas → better quality than UniPC
    sd_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
        sd_pipe.scheduler.config, use_karras_sigmas=True)
    if has_gpu:
        sd_pipe.enable_model_cpu_offload()
    sd_pipe.enable_attention_slicing()

    print("[3/4] Loading img2img refinement pipeline...")
    img2img_pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
        "runwayml/stable-diffusion-v1-5",
        safety_checker=None,
        torch_dtype=torch.float16 if has_gpu else torch.float32
    )
    img2img_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
        img2img_pipe.scheduler.config, use_karras_sigmas=True)
    if has_gpu:
        img2img_pipe.enable_model_cpu_offload()
    img2img_pipe.enable_attention_slicing()
    
    print("[4/4] Loading Lineart preprocessor...")
    lineart_processor = LineartDetector.from_pretrained("lllyasviel/Annotators")
    
    print("\n✅ All models loaded!")
    
    # Preprocess sketch
    print(f"\n📸 Preprocessing sketch: {args.sketch}")
    processed_sketch = preprocess_sketch(args.sketch, lineart_processor)
    
    # Save preprocessed sketch
    processed_path = output_dir / "preprocessed_sketch.png"
    processed_sketch.save(processed_path)
    print(f"   Saved to: {processed_path}")
    
    # Generate faces
    print(f"\n🎨 Generating {args.num_variations} faces (gender: {args.gender})...")
    print(f"   This will take ~{args.num_variations * 60} seconds on GPU, much longer on CPU")
    
    faces_raw = generate_faces(
        sketch_image=processed_sketch,
        sd_pipe=sd_pipe,
        num_images=args.num_variations,
        gender=args.gender,
        controlnet_scale=1.3,   # ↑ was 0.9
        guidance_scale=9.0,
        num_steps=40,           # ↑ was 30
        seed=args.seed
    )

    # Refine faces with LOWER strength to preserve identity
    print("\n✨ Refining with img2img (identity-preserving)...")
    faces_refined = refine_with_img2img(faces_raw, img2img_pipe, strength=0.20, seed=args.seed)
    
    # Save all faces
    print("\n💾 Saving generated faces...")
    for i, (raw, refined) in enumerate(zip(faces_raw, faces_refined)):
        raw.save(output_dir / f"face_{i+1}_raw.jpg")
        refined.save(output_dir / f"face_{i+1}_refined.jpg")
        print(f"   ✅ face_{i+1}_refined.jpg")
    
    # Create comparison visualization
    fig, axes = plt.subplots(2, args.num_variations, figsize=(5*args.num_variations, 10))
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
    print(f"\n✅ Comparison saved to: {output_dir / 'comparison.png'}")
    
    print("\n" + "="*70)
    print(f"  ✅ PIPELINE 1 COMPLETE!")
    print(f"  📂 Output: {output_dir}")
    print(f"  📊 Generated: {args.num_variations} faces")
    print("="*70)


# ============================================================================
#  COMMAND: BUILD FACE DATABASE
# ============================================================================

def cmd_build_database(args):
    """Pipeline 2: Build FAISS face database from photos"""
    
    print("\n" + "="*70)
    print("  PIPELINE 2: Build Face Database")
    print("="*70)
    
    # Check GPU for face model
    has_gpu = check_gpu()
    
    # Load face model
    print("\n[1/1] Loading ArcFace face recognition model...")
    face_model = FaceAnalysis(
        name='buffalo_l',
        providers=['CUDAExecutionProvider', 'CPUExecutionProvider'] if has_gpu else ['CPUExecutionProvider']
    )
    face_model.prepare(ctx_id=0 if has_gpu else -1, det_size=(640, 640))
    print("✅ ArcFace loaded!")
    
    # Extract embeddings
    print(f"\n🔢 Extracting face embeddings from: {args.photos}")
    
    embeddings_list = []
    metadata_list = []
    
    photo_dir = Path(args.photos)
    if not photo_dir.exists():
        print(f"❌ Error: Directory '{photo_dir}' not found!")
        return
    
    image_files = list(photo_dir.glob("*.jpg")) + list(photo_dir.glob("*.png")) + \
                  list(photo_dir.glob("*.jpeg")) + list(photo_dir.glob("*.bmp"))
    
    if len(image_files) == 0:
        print(f"❌ Error: No image files found in '{photo_dir}'")
        return
    
    for filepath in sorted(image_files):
        try:
            img = Image.open(filepath).convert("RGB")
            embedding = extract_face_embedding(img, face_model)
            
            if embedding is not None:
                embeddings_list.append(embedding)
                metadata_list.append({
                    'filename': filepath.name,
                    'filepath': str(filepath)
                })
                print(f"  ✅ {filepath.name} — face embedded")
            else:
                print(f"  ❌ {filepath.name} — no face detected, skipped")
        except Exception as e:
            print(f"  ❌ {filepath.name} — error: {e}")
    
    if len(embeddings_list) == 0:
        print("\n❌ No faces found! Add photos with clear faces to the database directory.")
        return
    
    # Build FAISS index
    print("\n🗂️  Building FAISS index...")
    embeddings_matrix = np.vstack(embeddings_list)
    faiss_index = faiss.IndexFlatIP(EMBEDDING_DIM)
    faiss_index.add(embeddings_matrix)
    
    # Save to disk
    index_dir = Path(args.index)
    index_dir.mkdir(parents=True, exist_ok=True)
    
    faiss.write_index(faiss_index, str(index_dir / "face_index.faiss"))
    with open(index_dir / "metadata.pkl", 'wb') as f:
        pickle.dump(metadata_list, f)
    
    print("\n" + "="*70)
    print(f"  ✅ FAISS Database Built!")
    print(f"  📊 Faces indexed: {faiss_index.ntotal}")
    print(f"  📐 Embedding dim: {EMBEDDING_DIM}")
    print(f"  🗂️ Index type: IndexFlatIP (Cosine Similarity)")
    print(f"  💾 Saved to: {index_dir}")
    print("="*70)


# ============================================================================
#  COMMAND: MATCH FACES
# ============================================================================

def ensemble_match(query_paths: list, face_model, faiss_index, metadata_list, top_k=5):
    """
    Ensemble matching: aggregate scores from multiple query images.
    Works much better than single-image matching for sketch-to-face.
    """
    score_map = defaultdict(list)
    filepath_map = {}
    weights = [1.0, 0.7, 0.5] + [0.3] * 100

    for qpath in query_paths:
        try:
            img = Image.open(qpath).convert("RGB")
        except Exception:
            continue
        emb = extract_face_embedding(img, face_model)
        if emb is None:
            # Try with upscaling
            arr = np.array(img)
            arr_up = cv2.resize(arr, (arr.shape[1]*2, arr.shape[0]*2), interpolation=cv2.INTER_CUBIC)
            emb = extract_face_embedding(Image.fromarray(arr_up), face_model)
        if emb is None:
            print(f"  ⚠️  No face in {Path(qpath).name}, skipping")
            continue
        emb_r = emb.reshape(1, -1)
        distances, indices = faiss_index.search(emb_r, faiss_index.ntotal)
        for idx, score in zip(indices[0], distances[0]):
            if idx == -1:
                continue
            meta = metadata_list[idx]
            score_map[meta['filename']].append(float(score) * 100)
            filepath_map[meta['filename']] = meta['filepath']

    aggregated = []
    for filename, scores in score_map.items():
        scores_sorted = sorted(scores, reverse=True)
        agg = sum(s * w for s, w in zip(scores_sorted, weights))
        aggregated.append({
            'filename': filename,
            'filepath': filepath_map[filename],
            'aggregate_score': agg,
            'best_similarity': scores_sorted[0],
            'num_votes': len(scores_sorted)
        })

    aggregated.sort(key=lambda x: x['aggregate_score'], reverse=True)
    results = []
    for rank, item in enumerate(aggregated[:top_k]):
        results.append({
            'rank': rank + 1,
            'filename': item['filename'],
            'filepath': item['filepath'],
            'similarity': item['best_similarity'],
            'aggregate_score': item['aggregate_score'],
            'num_votes': item['num_votes']
        })
    return results


def cmd_match(args):
    """Pipeline 3: Match generated face(s) against database using ensemble voting"""

    print("\n" + "="*70)
    print("  PIPELINE 3: Ensemble Face Matching")
    print("="*70)

    has_gpu = check_gpu()

    print("\n[1/2] Loading ArcFace model...")
    face_model = FaceAnalysis(
        name='buffalo_l',
        providers=['CUDAExecutionProvider', 'CPUExecutionProvider'] if has_gpu else ['CPUExecutionProvider']
    )
    face_model.prepare(ctx_id=0 if has_gpu else -1, det_size=(640, 640))

    print("[2/2] Loading FAISS database...")
    index_dir = Path(args.database)

    if not (index_dir / "face_index.faiss").exists():
        print(f"❌ Error: Database not found at {index_dir}")
        print("   Run 'python sketch_local.py build-db' first!")
        return

    faiss_index = faiss.read_index(str(index_dir / "face_index.faiss"))
    with open(index_dir / "metadata.pkl", 'rb') as f:
        metadata_list = pickle.load(f)
    print(f"✅ Database loaded: {faiss_index.ntotal} faces")

    # Support comma-separated list of query images for ensemble
    query_paths = [q.strip() for q in args.query.split(',') if q.strip()]
    print(f"\n🔍 Ensemble matching with {len(query_paths)} query image(s)...")

    top_k = min(args.top_k, faiss_index.ntotal)
    match_results = ensemble_match(query_paths, face_model, faiss_index, metadata_list, top_k)

    print("\n" + "="*70)
    print("        ENSEMBLE MATCH RESULTS")
    print("="*70)
    for r in match_results:
        conf = r['similarity']
        if conf > 60:
            status = "🟢 HIGH"
        elif conf > 40:
            status = "🟡 MEDIUM"
        else:
            status = "🔴 LOW"
        print(f"  #{r['rank']}  {r['filename']:<35} best={conf:.1f}%  "
              f"agg={r['aggregate_score']:.1f}  votes={r['num_votes']}  [{status}]")
    print("="*70)
    
    # Save results
    if args.output:
        output_dir = Path(args.output)
        output_dir.mkdir(parents=True, exist_ok=True)

        with open(output_dir / "results.json", 'w') as f:
            json.dump(match_results, f, indent=2)

        # Visualization: use first valid query image as reference
        ref_img = None
        for qp in query_paths:
            try:
                ref_img = Image.open(qp).convert("RGB")
                break
            except Exception:
                pass

        n_results = len(match_results)
        fig, axes = plt.subplots(1, n_results + 1, figsize=(5 * (n_results + 1), 5))

        if ref_img:
            axes[0].imshow(ref_img)
            axes[0].set_title("Query\n(Generated)", fontsize=12, fontweight='bold', color='blue')
        else:
            axes[0].text(0.5, 0.5, 'Query', ha='center', va='center')
        axes[0].axis('off')

        for i, r in enumerate(match_results):
            img = Image.open(r['filepath'])
            axes[i+1].imshow(img)
            conf = r['similarity']
            color = 'green' if conf > 60 else 'orange' if conf > 40 else 'red'
            label = 'HIGH' if conf > 60 else 'MEDIUM' if conf > 40 else 'LOW'
            axes[i+1].set_title(
                f"#{r['rank']}: {r['filename']}\n"
                f"{conf:.1f}% — {label}  votes={r['num_votes']}",
                fontsize=10, fontweight='bold', color=color
            )
            axes[i+1].axis('off')

        plt.suptitle("Ensemble Face Matching Results", fontsize=16, fontweight='bold')
        plt.tight_layout()
        plt.savefig(output_dir / "matches.png", dpi=150, bbox_inches='tight')

        print(f"\n✅ Results saved to: {output_dir}")
        print(f"   - results.json")
        print(f"   - matches.png")


# ============================================================================
#  MAIN CLI
# ============================================================================

def main():
    parser = argparse.ArgumentParser(
        description="ID-DiffSketch: Sketch-to-Face Generation and Matching Pipeline",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=__doc__
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Command to run')
    
    # Command: generate
    gen_parser = subparsers.add_parser('generate', help='Generate faces from sketch')
    gen_parser.add_argument('--sketch', required=True, help='Path to sketch image')
    gen_parser.add_argument('--output', required=True, help='Output directory for generated faces')
    gen_parser.add_argument('--gender', default='male', choices=['male', 'female'], help='Gender for generation')
    gen_parser.add_argument('--num-variations', type=int, default=4, help='Number of face variations to generate')
    gen_parser.add_argument('--seed', type=int, default=DEFAULT_SEED, help='Random seed for reproducibility')
    
    # Command: build-db
    db_parser = subparsers.add_parser('build-db', help='Build face database from photos')
    db_parser.add_argument('--photos', required=True, help='Directory containing suspect photos')
    db_parser.add_argument('--index', required=True, help='Output directory for FAISS index')
    
    # Command: match
    match_parser = subparsers.add_parser('match', help='Match face against database')
    match_parser.add_argument('--query', required=True, help='Path to query face image')
    match_parser.add_argument('--database', required=True, help='Path to FAISS database directory')
    match_parser.add_argument('--top-k', type=int, default=5, help='Number of top matches to return')
    match_parser.add_argument('--output', help='Output directory for results (optional)')
    
    args = parser.parse_args()
    
    if args.command == 'generate':
        cmd_generate(args)
    elif args.command == 'build-db':
        cmd_build_database(args)
    elif args.command == 'match':
        cmd_match(args)
    else:
        parser.print_help()


if __name__ == "__main__":
    main()
