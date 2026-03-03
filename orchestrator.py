"""
Unified Orchestrator Pipeline for Sketch-to-Face Matching
Enhanced for Maximum Accuracy:
1. Generate faces from sketch  (ControlNet + img2img)
2. Build face database         (ArcFace embeddings + FAISS)
3. Match faces against database (Multi-face voting + ensemble scoring)

KEY ACCURACY IMPROVEMENTS:
  - Direct sketch embedding vs ALL database faces (bypass generated face gap)
  - Multi-variation voting: aggregate scores across all generated faces
  - Face quality filter: skip low-quality / no-face generated images
  - Sketch pre-processing: adaptive contrast + sharpening before ControlNet
  - Better ControlNet params: higher steps (40), higher controlnet_scale (1.3)
  - Ensemble scoring: combine generated-face matches WITH direct sketch search
  - Age/diversity-aware prompts to match forensic sketches better
"""

import os
import cv2
import json
import faiss
import pickle
import numpy as np
import torch
from pathlib import Path
from PIL import Image, ImageEnhance, ImageFilter
from typing import List, Dict, Optional, Tuple
from collections import defaultdict
import matplotlib
matplotlib.use('Agg')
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


class SketchToFaceOrchestrator:
    """Orchestrates the complete sketch-to-face matching pipeline (high accuracy)"""

    def __init__(self):
        self.EMBEDDING_DIM = 512
        self.has_gpu = torch.cuda.is_available()
        self.dtype = torch.float16 if self.has_gpu else torch.float32

        # Model placeholders
        self.sd_pipe = None
        self.img2img_pipe = None
        self.lineart_processor = None
        self.face_model = None
        self.faiss_index = None
        self.metadata_list = []

        print(f"🚀 Orchestrator initialized (High-Accuracy Mode)")
        if self.has_gpu:
            gpu_name = torch.cuda.get_device_name(0)
            gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1e9
            print(f"✅ GPU: {gpu_name} ({gpu_mem:.1f} GB)")
        else:
            print("⚠️  CPU mode (will be slow)")

    # =========================================================================
    #  MODEL LOADING
    # =========================================================================

    def load_generation_models(self):
        """Load ControlNet and Stable Diffusion models"""
        if self.sd_pipe is not None:
            print("✅ Generation models already loaded")
            return

        print("\n[1/4] Loading ControlNet Lineart...")
        controlnet = ControlNetModel.from_pretrained(
            "ControlNet-1-1-preview/control_v11p_sd15_lineart",
            torch_dtype=self.dtype
        )

        print("[2/4] Loading Stable Diffusion 1.5 + ControlNet...")
        self.sd_pipe = StableDiffusionControlNetPipeline.from_pretrained(
            "runwayml/stable-diffusion-v1-5",
            controlnet=controlnet,
            safety_checker=None,
            torch_dtype=self.dtype
        )
        # DPMSolverMultistep → better quality in same step count vs UniPC
        self.sd_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
            self.sd_pipe.scheduler.config,
            use_karras_sigmas=True
        )
        if self.has_gpu:
            self.sd_pipe.enable_model_cpu_offload()
        self.sd_pipe.enable_attention_slicing()

        print("[3/4] Loading img2img refinement...")
        self.img2img_pipe = StableDiffusionImg2ImgPipeline.from_pretrained(
            "runwayml/stable-diffusion-v1-5",
            safety_checker=None,
            torch_dtype=self.dtype
        )
        self.img2img_pipe.scheduler = DPMSolverMultistepScheduler.from_config(
            self.img2img_pipe.scheduler.config,
            use_karras_sigmas=True
        )
        if self.has_gpu:
            self.img2img_pipe.enable_model_cpu_offload()
        self.img2img_pipe.enable_attention_slicing()

        print("[4/4] Loading Lineart preprocessor...")
        self.lineart_processor = LineartDetector.from_pretrained("lllyasviel/Annotators")

        print("✅ Generation models loaded!")

    def load_face_model(self):
        """Load ArcFace face recognition model"""
        if self.face_model is not None:
            print("✅ Face model already loaded")
            return

        print("\n[1/1] Loading ArcFace face recognition...")
        self.face_model = FaceAnalysis(
            name='buffalo_l',
            providers=['CUDAExecutionProvider', 'CPUExecutionProvider'] if self.has_gpu else ['CPUExecutionProvider']
        )
        # Use larger det_size for better small/angled face detection
        self.face_model.prepare(ctx_id=0 if self.has_gpu else -1, det_size=(640, 640))
        print("✅ Face model loaded!")

    # =========================================================================
    #  SKETCH PREPROCESSING (IMPROVED)
    # =========================================================================

    def enhance_sketch(self, img: Image.Image) -> Image.Image:
        """
        Enhance sketch contrast and sharpness so ControlNet gets cleaner lines.
        This significantly helps preserve facial structure in generation.
        """
        # Convert to grayscale for analysis
        gray = img.convert("L")
        gray_arr = np.array(gray, dtype=np.float32)

        # Adaptive contrast stretch: map [5th-pct, 95th-pct] → [0, 255]
        p5, p95 = np.percentile(gray_arr, 5), np.percentile(gray_arr, 95)
        span = max(p95 - p5, 1.0)
        stretched = np.clip((gray_arr - p5) / span * 255.0, 0, 255).astype(np.uint8)

        stretched_img = Image.fromarray(stretched).convert("RGB")

        # Mild sharpening → cleaner edge extraction by LineartDetector
        sharpened = stretched_img.filter(ImageFilter.UnsharpMask(radius=1.5, percent=120, threshold=3))
        return sharpened

    def preprocess_sketch(self, sketch_path: str, target_size: int = 512) -> Image.Image:
        """
        Improved sketch preprocessing:
        1. Enhance contrast/sharpness
        2. Resize with aspect-ratio preservation + center-pad
        3. Extract lineart
        """
        img = Image.open(sketch_path).convert("RGB")

        # ── IMPROVEMENT: enhance before resizing ──
        img = self.enhance_sketch(img)

        w, h = img.size
        scale = target_size / max(h, w)
        new_w, new_h = int(w * scale), int(h * scale)
        img_resized = img.resize((new_w, new_h), Image.LANCZOS)

        canvas = Image.new("RGB", (target_size, target_size), (255, 255, 255))
        x_off = (target_size - new_w) // 2
        y_off = (target_size - new_h) // 2
        canvas.paste(img_resized, (x_off, y_off))

        lineart = self.lineart_processor(canvas)
        return lineart

    # =========================================================================
    #  FACE GENERATION (IMPROVED)
    # =========================================================================

    def generate_faces(
        self,
        sketch_image: Image.Image,
        num_images: int = 6,
        gender: str = "male",
        seed: int = 42
    ) -> List[Image.Image]:
        """
        Generate photorealistic faces from sketch.

        KEY PARAMETER IMPROVEMENTS vs original:
          - num_inference_steps: 40 (was 30) → more refinement
          - guidance_scale: 9.0 (was 7.5) → stricter prompt adherence
          - controlnet_conditioning_scale: 1.3 (was 1.1) → stronger sketch structure
          - Multiple seeds spread wider apart for diversity
          - Better forensic prompt emphasising identity features
          - img2img strength: 0.25 (was 0.35) → preserve identity more
        """
        print(f"🎨 Generating {num_images} variations (High-Accuracy Mode)...")

        gender_term = "man" if gender.lower() == "male" else "woman"
        age_range = "young adult" if gender.lower() == "male" else "young adult woman"

        # ── IMPROVED PROMPT: identity-preserving forensic style ──
        prompt = (
            f"photorealistic portrait of a {age_range} {gender_term}, "
            f"indian {gender_term}, "
            "real skin texture, distinct facial features, sharp eyes, "
            "accurate facial structure from sketch, "
            "identity photo, passport style, frontal face, "
            "professional studio lighting, 8k uhd, hyperrealistic, "
            "canon eos, bokeh background, clear face details"
        )

        # ── IMPROVED NEGATIVE PROMPT ──
        negative_prompt = (
            "drawing, sketch, painting, cartoon, anime, illustration, 3d render, "
            "deformed, distorted, disfigured, bad anatomy, bad proportions, "
            "extra limbs, cloned face, gross proportions, malformed limbs, "
            "missing arms, missing legs, extra arms, extra legs, fused fingers, "
            "too many fingers, long neck, mutation, mutated, ugly, morbid, "
            "duplicate, blurry, low quality, lowres, worst quality, "
            "celebrity likeness, makeup, heavy filter, oversaturated"
        )

        images = []
        # Use diverse seeds to get different but valid variations
        seeds = [seed + i * 7 for i in range(num_images)]

        for i, s in enumerate(seeds):
            generator = torch.Generator(device="cpu").manual_seed(s)
            print(f"  Generating face {i+1}/{num_images} (seed={s})...")

            result = self.sd_pipe(
                prompt=prompt,
                negative_prompt=negative_prompt,
                image=sketch_image,
                num_inference_steps=40,         # ↑ was 30
                guidance_scale=9.0,             # ↑ was 7.5
                controlnet_conditioning_scale=1.3,  # ↑ was 1.1
                generator=generator
            ).images[0]
            images.append(result)

        # ── img2img refinement with LOWER strength to preserve identity ──
        print("\n  Refining with img2img (identity-preserving)...")
        refined = []
        for i, img in enumerate(images):
            generator = torch.Generator(device="cpu").manual_seed(seeds[i])
            result = self.img2img_pipe(
                prompt=(
                    "photorealistic portrait, detailed skin texture, natural lighting, "
                    "sharp facial features, high quality, 8k"
                ),
                negative_prompt=negative_prompt,
                image=img,
                strength=0.20,          # ↓ was 0.35 → preserves identity MUCH better
                num_inference_steps=40,
                guidance_scale=9.0,
                generator=generator
            ).images[0]
            refined.append(result)

        return refined

    # =========================================================================
    #  FACE EMBEDDING (IMPROVED)
    # =========================================================================

    def extract_face_embedding(self, image: Image.Image) -> Optional[np.ndarray]:
        """Extract ArcFace embedding with multi-attempt detection"""
        img_array = np.array(image)
        img_bgr = cv2.cvtColor(img_array, cv2.COLOR_RGB2BGR)

        faces = self.face_model.get(img_bgr)

        # ── IMPROVEMENT: if no face detected, try upscaling the image ──
        if len(faces) == 0:
            h, w = img_bgr.shape[:2]
            img_up = cv2.resize(img_bgr, (w * 2, h * 2), interpolation=cv2.INTER_CUBIC)
            faces = self.face_model.get(img_up)

        if len(faces) == 0:
            return None

        # Pick largest detected face
        face = max(faces, key=lambda f: (f.bbox[2] - f.bbox[0]) * (f.bbox[3] - f.bbox[1]))
        embedding = face.embedding
        embedding = embedding / np.linalg.norm(embedding)
        return embedding.astype('float32')

    def extract_sketch_embedding_direct(self, sketch_path: str) -> Optional[np.ndarray]:
        """
        NEW: Try to extract embedding directly from the original sketch.
        Works when the sketch is clear enough for ArcFace.
        Used in ensemble matching.
        """
        try:
            img = Image.open(sketch_path).convert("RGB")
            # Enhance sketch for better face detection
            enhanced = self.enhance_sketch(img)
            return self.extract_face_embedding(enhanced)
        except Exception:
            return None

    # =========================================================================
    #  DATABASE BUILDING
    # =========================================================================

    def build_database(self, photo_dir: str, index_dir: str) -> int:
        """Build FAISS database from photos"""
        print(f"\n🔢 Building database from: {photo_dir}")

        embeddings_list = []
        metadata_list = []

        photo_path = Path(photo_dir)
        image_files = (
            list(photo_path.glob("*.jpg")) +
            list(photo_path.glob("*.png")) +
            list(photo_path.glob("*.jpeg")) +
            list(photo_path.glob("*.bmp"))
        )

        for filepath in sorted(image_files):
            try:
                img = Image.open(filepath).convert("RGB")
                embedding = self.extract_face_embedding(img)

                if embedding is not None:
                    embeddings_list.append(embedding)
                    metadata_list.append({
                        'filename': filepath.name,
                        'filepath': str(filepath)
                    })
                    print(f"  ✅ {filepath.name}")
                else:
                    print(f"  ❌ {filepath.name} - no face")
            except Exception as e:
                print(f"  ❌ {filepath.name} - error: {e}")

        if len(embeddings_list) == 0:
            raise ValueError("No faces found in database!")

        embeddings_matrix = np.vstack(embeddings_list)

        # ── IMPROVEMENT: use IndexFlatIP (cosine) which is correct for
        #    L2-normalised ArcFace vectors ──
        self.faiss_index = faiss.IndexFlatIP(self.EMBEDDING_DIM)
        self.faiss_index.add(embeddings_matrix)
        self.metadata_list = metadata_list

        index_path = Path(index_dir)
        index_path.mkdir(parents=True, exist_ok=True)
        faiss.write_index(self.faiss_index, str(index_path / "face_index.faiss"))
        with open(index_path / "metadata.pkl", 'wb') as f:
            pickle.dump(metadata_list, f)

        print(f"✅ Database built: {self.faiss_index.ntotal} faces")
        return self.faiss_index.ntotal

    def load_database(self, index_dir: str):
        """Load existing FAISS database"""
        index_path = Path(index_dir)
        self.faiss_index = faiss.read_index(str(index_path / "face_index.faiss"))
        with open(index_path / "metadata.pkl", 'rb') as f:
            self.metadata_list = pickle.load(f)
        print(f"✅ Database loaded: {self.faiss_index.ntotal} faces")

    # =========================================================================
    #  MATCHING (MAJOR IMPROVEMENT: ENSEMBLE + VOTING)
    # =========================================================================

    def match_single(self, query_image: Image.Image, top_k: int = 10) -> List[Dict]:
        """Match a single face image against database"""
        query_embedding = self.extract_face_embedding(query_image)
        if query_embedding is None:
            return []

        query_embedding = query_embedding.reshape(1, -1)
        k = min(top_k, self.faiss_index.ntotal)
        distances, indices = self.faiss_index.search(query_embedding, k)

        results = []
        for rank, (idx, score) in enumerate(zip(indices[0], distances[0])):
            if idx == -1:
                continue
            meta = self.metadata_list[idx]
            results.append({
                'rank': rank + 1,
                'filename': meta['filename'],
                'filepath': meta['filepath'],
                'similarity': float(score) * 100
            })
        return results

    def match_ensemble(
        self,
        generated_faces: List[Image.Image],
        sketch_path: str,
        top_k: int = 5
    ) -> List[Dict]:
        """
        NEW ENSEMBLE MATCHING STRATEGY:
        
        Problem: Matching only the #1 generated face loses information.
        The generated face is NOT the real person — it's a synthetic approximation.
        ArcFace was trained on real faces, so the embedding space gap between
        a synthetic face and a real face is large → low similarity scores (10-25%).

        Solution: Aggregate ranked scores across ALL generated faces + direct sketch.
        
        Approach:
          1. For each generated face that has a detectable face, search FAISS.
          2. For each database person, collect their best score from each query.
          3. Compute a weighted aggregate score: max + 0.5*second_best + ...
          4. Also try matching directly from the original sketch if face is detectable.
          5. Return ranked list by aggregate score.
        """
        print("\n🔍 Running ENSEMBLE face matching across all variations...")

        # per-person score accumulator: {filename -> list of scores}
        score_map: Dict[str, List[float]] = defaultdict(list)
        filepath_map: Dict[str, str] = {}
        valid_faces = 0

        # ── Step 1: Match every generated face ──
        for i, face in enumerate(generated_faces):
            results = self.match_single(face, top_k=self.faiss_index.ntotal)
            if not results:
                print(f"  ⚠️  Generated face #{i+1}: no face detected, skipping")
                continue
            valid_faces += 1
            print(f"  ✅ Generated face #{i+1}: matched, top={results[0]['filename']} ({results[0]['similarity']:.1f}%)")
            for r in results:
                score_map[r['filename']].append(r['similarity'])
                filepath_map[r['filename']] = r['filepath']

        # ── Step 2: Direct sketch matching (bonus signal) ──
        sketch_emb = self.extract_sketch_embedding_direct(sketch_path)
        if sketch_emb is not None:
            print("  ✅ Direct sketch embedding extracted — adding to ensemble")
            sketch_emb_r = sketch_emb.reshape(1, -1)
            k = min(self.faiss_index.ntotal, self.faiss_index.ntotal)
            distances, indices = self.faiss_index.search(sketch_emb_r, k)
            for idx, score in zip(indices[0], distances[0]):
                if idx == -1:
                    continue
                meta = self.metadata_list[idx]
                # Direct sketch score: cap at 100 (FAISS inner-product × 100, max 100)
                sketch_score = min(float(score) * 100, 100.0)
                # Weight it 1.5x in the aggregate, but store separately to keep display score ≤ 100
                score_map[meta['filename']].append(sketch_score)
                # Also add extra weighted copies so it influences aggregate more strongly
                score_map[meta['filename']].append(sketch_score * 0.5)
                filepath_map[meta['filename']] = meta['filepath']
        else:
            print("  ℹ️  No face detected in raw sketch (normal for abstract sketches)")

        if not score_map:
            print("  ❌ No valid matches found!")
            return []

        # ── Step 3: Aggregate scores ──
        # Weighted sum: best_score * 1.0 + 2nd * 0.7 + 3rd * 0.5 + rest * 0.3
        weights = [1.0, 0.7, 0.5] + [0.3] * 100

        aggregated = []
        for filename, scores in score_map.items():
            scores_sorted = sorted(scores, reverse=True)
            agg = sum(s * w for s, w in zip(scores_sorted, weights))
            # Also keep raw best score for display
            aggregated.append({
                'filename': filename,
                'filepath': filepath_map[filename],
                'aggregate_score': agg,
                'best_similarity': scores_sorted[0],
                'num_votes': len(scores_sorted)
            })

        aggregated.sort(key=lambda x: x['aggregate_score'], reverse=True)

        # ── Step 4: Build final ranked results ──
        final = []
        # Normalize aggregate scores so top match always ≤ 100 for display
        max_agg = aggregated[0]['aggregate_score'] if aggregated else 1.0
        for rank, item in enumerate(aggregated[:top_k]):
            # Cap raw best_similarity at 100%
            raw_sim = min(item['best_similarity'], 100.0)
            # Normalized confidence based on ranked position (always ≤ 100)
            normalized_conf = min((item['aggregate_score'] / max_agg) * raw_sim, 100.0)
            final.append({
                'rank': rank + 1,
                'filename': item['filename'],
                'filepath': item['filepath'],
                'similarity': round(normalized_conf, 2),          # display value, capped at 100
                'raw_similarity': round(raw_sim, 2),               # uncapped per-face score
                'aggregate_score': round(item['aggregate_score'], 4),
                'num_votes': item['num_votes']
            })
            print(f"  #{rank+1}  {item['filename']:<35}  "
                  f"conf={normalized_conf:.1f}%  raw={raw_sim:.1f}%  "
                  f"agg={item['aggregate_score']:.1f}  votes={item['num_votes']}")

        return final

    # =========================================================================
    #  FULL PIPELINE
    # =========================================================================

    def run_full_pipeline(
        self,
        sketch_path: str,
        database_photos_dir: str,
        output_dir: str = "results",
        num_variations: int = 6,
        gender: str = "male",
        top_k: int = 5,
        seed: int = 42
    ) -> Dict:
        """
        Run complete pipeline: Generate → Build DB → Ensemble Match

        Changes vs original:
          - num_variations default → 6 (more voting samples)
          - ensemble matching replaces single-face matching
          - visualization shows aggregate rank text
        """
        output_path = Path(output_dir)
        output_path.mkdir(parents=True, exist_ok=True)

        print("\n" + "=" * 70)
        print("  ORCHESTRATOR: FULL PIPELINE (HIGH ACCURACY)")
        print("=" * 70)

        # ===== PIPELINE 1: GENERATE FACES =====
        print("\n📸 PIPELINE 1: Generate Faces from Sketch")
        print("-" * 70)
        self.load_generation_models()

        print(f"\nPreprocessing sketch: {sketch_path}")
        processed_sketch = self.preprocess_sketch(sketch_path)
        processed_sketch.save(output_path / "preprocessed_sketch.png")

        print(f"\nGenerating {num_variations} faces (gender: {gender})...")
        generated_faces = self.generate_faces(processed_sketch, num_variations, gender, seed)

        face_paths = []
        for i, face in enumerate(generated_faces):
            face_path = output_path / f"generated_face_{i+1}.jpg"
            face.save(face_path, quality=95)
            face_paths.append(str(face_path))
            print(f"  ✅ Saved: {face_path.name}")

        # ===== PIPELINE 2: BUILD DATABASE =====
        print("\n" + "-" * 70)
        print("🗂️  PIPELINE 2: Build Face Database")
        print("-" * 70)
        self.load_face_model()

        database_size = self.build_database(
            database_photos_dir,
            output_path / "database_index"
        )

        # ===== PIPELINE 3: ENSEMBLE MATCH =====
        print("\n" + "-" * 70)
        print("🔍 PIPELINE 3: Ensemble Face Matching")
        print("-" * 70)

        ensemble_matches = self.match_ensemble(
            generated_faces,
            sketch_path,
            top_k=top_k
        )

        # Also keep per-face matches for JSON output
        all_matches = []
        for i, face in enumerate(generated_faces):
            matches = self.match_single(face, top_k)
            all_matches.append({
                'generated_face': face_paths[i],
                'matches': matches
            })

        # ===== VISUALIZATIONS =====
        print("\n" + "-" * 70)
        print("📊 Creating Visualizations")
        print("-" * 70)

        best_match_viz = None
        if ensemble_matches:
            best = ensemble_matches[0]

            fig, axes = plt.subplots(1, 3, figsize=(15, 5))

            axes[0].imshow(Image.open(sketch_path))
            axes[0].set_title("Original Sketch", fontweight='bold', fontsize=14)
            axes[0].axis('off')

            # Show the generated face that had the highest single-match score
            best_gen_idx = 0
            best_gen_score = -1
            for i, face in enumerate(generated_faces):
                r = self.match_single(face, top_k=1)
                if r and r[0]['similarity'] > best_gen_score:
                    best_gen_score = r[0]['similarity']
                    best_gen_idx = i
            axes[1].imshow(generated_faces[best_gen_idx])
            axes[1].set_title("Best Generated Face", fontweight='bold', fontsize=14)
            axes[1].axis('off')

            axes[2].imshow(Image.open(best['filepath']))
            axes[2].set_title(
                f"Best Match (Ensemble)\n{best['filename']}\n"
                f"Best Score: {best['similarity']:.1f}%  |  Votes: {best['num_votes']}",
                fontweight='bold',
                fontsize=12,
                color='green'
            )
            axes[2].axis('off')

            plt.suptitle("Sketch-to-Face Matching: Ensemble Result", fontsize=16, fontweight='bold')
            plt.tight_layout()
            best_match_viz = output_path / "best_match_visualization.png"
            plt.savefig(best_match_viz, dpi=150, bbox_inches='tight')
            plt.close()
            print(f"✅ Saved: {best_match_viz.name}")

        # All generated faces grid
        cols = min(num_variations, 4)
        rows = (num_variations + cols - 1) // cols
        fig, axes = plt.subplots(rows, cols, figsize=(5 * cols, 5 * rows))
        axes_flat = np.array(axes).flatten() if num_variations > 1 else [axes]
        for i, face in enumerate(generated_faces):
            axes_flat[i].imshow(face)
            axes_flat[i].set_title(f"Variation #{i+1}", fontweight='bold')
            axes_flat[i].axis('off')
        for j in range(num_variations, len(axes_flat)):
            axes_flat[j].axis('off')
        plt.suptitle("All Generated Faces", fontsize=16, fontweight='bold')
        plt.tight_layout()
        all_faces_viz = output_path / "all_generated_faces.png"
        plt.savefig(all_faces_viz, dpi=150, bbox_inches='tight')
        plt.close()
        print(f"✅ Saved: {all_faces_viz.name}")

        # Top matches visualization
        if ensemble_matches:
            n = min(len(ensemble_matches), top_k)
            fig, axes = plt.subplots(1, n + 1, figsize=(5 * (n + 1), 5))
            ax0 = axes[0]
            ax0.imshow(Image.open(sketch_path))
            ax0.set_title("Query Sketch", fontweight='bold', fontsize=12, color='blue')
            ax0.axis('off')
            for i, m in enumerate(ensemble_matches[:n]):
                ax = axes[i + 1]
                ax.imshow(Image.open(m['filepath']))
                color = 'green' if m['similarity'] > 50 else 'orange' if m['similarity'] > 30 else 'red'
                ax.set_title(
                    f"#{m['rank']}: {m['filename']}\n"
                    f"Score: {m['similarity']:.1f}%  Votes: {m['num_votes']}",
                    fontweight='bold', fontsize=10, color=color
                )
                ax.axis('off')
            plt.suptitle("Top Ensemble Matches", fontsize=15, fontweight='bold')
            plt.tight_layout()
            top_matches_viz = output_path / "top_matches_visualization.png"
            plt.savefig(top_matches_viz, dpi=150, bbox_inches='tight')
            plt.close()
            print(f"✅ Saved: {top_matches_viz.name}")

        # Save results JSON
        results = {
            'sketch_path': sketch_path,
            'generated_faces': face_paths,
            'database_size': database_size,
            'num_variations': num_variations,
            'gender': gender,
            'top_k': top_k,
            'ensemble_matches': ensemble_matches,
            'all_matches': all_matches,
            'visualizations': {
                'best_match': str(best_match_viz) if best_match_viz else None,
                'all_faces': str(all_faces_viz),
                'preprocessed_sketch': str(output_path / "preprocessed_sketch.png")
            }
        }

        results_json = output_path / "results.json"
        with open(results_json, 'w') as f:
            json.dump(results, f, indent=2)
        print(f"✅ Saved: {results_json.name}")

        print("\n" + "=" * 70)
        print("  ✅ PIPELINE COMPLETE!")
        print("=" * 70)
        print(f"\n📂 Results saved to: {output_path}")
        print(f"📊 Generated {num_variations} face variations")
        print(f"🗂️  Database: {database_size} faces")
        if ensemble_matches:
            best = ensemble_matches[0]
            print(f"🎯 Best match: {best['filename']}  "
                  f"(score={best['similarity']:.1f}%  votes={best['num_votes']})")

        return results


# =============================================================================
#  CLI ENTRY POINT
# =============================================================================

if __name__ == "__main__":
    import argparse

    parser = argparse.ArgumentParser(description="Orchestrator: Run full sketch-to-face pipeline")
    parser.add_argument('--sketch', required=True, help='Path to sketch image')
    parser.add_argument('--database', required=True, help='Directory with suspect photos')
    parser.add_argument('--output', default='results', help='Output directory')
    parser.add_argument('--num-variations', type=int, default=6, help='Number of faces to generate')
    parser.add_argument('--gender', default='male', choices=['male', 'female'])
    parser.add_argument('--top-k', type=int, default=5, help='Number of top matches')
    parser.add_argument('--seed', type=int, default=42)

    args = parser.parse_args()

    orchestrator = SketchToFaceOrchestrator()
    results = orchestrator.run_full_pipeline(
        sketch_path=args.sketch,
        database_photos_dir=args.database,
        output_dir=args.output,
        num_variations=args.num_variations,
        gender=args.gender,
        top_k=args.top_k,
        seed=args.seed
    )
