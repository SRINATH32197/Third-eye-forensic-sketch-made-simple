"""
FastAPI Backend for Sketch-to-Face Matching System
Provides REST APIs for the web UI
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse
from pydantic import BaseModel
from typing import List, Optional
import shutil
import os
from pathlib import Path
import json
import asyncio
from datetime import datetime

from orchestrator import SketchToFaceOrchestrator

# Initialize FastAPI
app = FastAPI(
    title="Sketch-to-Face API",
    description="AI-powered forensic sketch-to-photo matching system",
    version="1.0.0"
)

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # In production, specify exact origins
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Directories
UPLOAD_DIR = Path("uploads")
DATABASE_DIR = Path("database/images")
RESULTS_DIR = Path("results")
STATIC_DIR = Path("static")

# Create directories
for dir_path in [UPLOAD_DIR, DATABASE_DIR, RESULTS_DIR, STATIC_DIR]:
    dir_path.mkdir(parents=True, exist_ok=True)

# Mount static files
app.mount("/static",   StaticFiles(directory=str(STATIC_DIR)),   name="static")
app.mount("/results",  StaticFiles(directory=str(RESULTS_DIR)),  name="results")
app.mount("/uploads",  StaticFiles(directory=str(UPLOAD_DIR)),   name="uploads")
app.mount("/database", StaticFiles(directory="database"),         name="database")

# Global orchestrator instance
orchestrator = SketchToFaceOrchestrator()

# ============================================================================
#  MODELS
# ============================================================================

class PipelineConfig(BaseModel):
    num_variations: int = 6   # More variations → better ensemble voting
    gender: str = "male"
    top_k: int = 5
    seed: int = 42

class MatchResult(BaseModel):
    rank: int
    filename: str
    similarity: float

class PipelineStatus(BaseModel):
    status: str
    message: str
    progress: Optional[int] = None

# ============================================================================
#  ENDPOINTS
# ============================================================================

@app.get("/")
async def root():
    """API root"""
    return {
        "name": "Sketch-to-Face API",
        "version": "1.0.0",
        "status": "running",
        "endpoints": {
            "upload_sketch": "/api/upload-sketch",
            "upload_suspects": "/api/upload-suspects",
            "run_pipeline": "/api/run-pipeline",
            "get_results": "/api/results/{job_id}",
            "database_status": "/api/database/status"
        }
    }

@app.get("/api/health")
async def health_check():
    """Health check endpoint"""
    return {
        "status": "healthy",
        "timestamp": datetime.now().isoformat(),
        "gpu_available": orchestrator.has_gpu
    }

@app.post("/api/upload-sketch")
async def upload_sketch(file: UploadFile = File(...)):
    """Upload sketch image"""
    try:
        # Validate file type by extension (MIME type is unreliable for drag-and-drop on Windows)
        original_name = file.filename or ""
        ext = Path(original_name).suffix.lower()
        allowed_exts = {'.jpg', '.jpeg', '.png', '.bmp', '.webp', '.tiff', '.tif'}
        # Also accept if content_type starts with image/
        is_image_mime = (file.content_type or '').startswith('image/')
        if ext not in allowed_exts and not is_image_mime:
            raise HTTPException(400, f"File must be an image. Got: {file.content_type}, ext: {ext}")
        
        # Preserve original extension, fall back to .jpg
        save_ext = ext if ext in allowed_exts else '.jpg'
        file_path = UPLOAD_DIR / f"sketch_{datetime.now().strftime('%Y%m%d_%H%M%S')}{save_ext}"
        with open(file_path, "wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return {
            "success": True,
            "filename": file_path.name,
            "path": str(file_path),
            "message": "Sketch uploaded successfully"
        }
    
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, f"Upload failed: {str(e)}")

@app.post("/api/upload-suspects")
async def upload_suspects(files: List[UploadFile] = File(...)):
    """Upload multiple suspect photos"""
    try:
        uploaded_files = []
        
        for file in files:
            if not file.content_type.startswith('image/'):
                continue
            
            # Save file
            file_path = DATABASE_DIR / file.filename
            with open(file_path, "wb") as buffer:
                shutil.copyfileobj(file.file, buffer)
            
            uploaded_files.append(file.filename)
        
        return {
            "success": True,
            "uploaded": len(uploaded_files),
            "files": uploaded_files,
            "message": f"Uploaded {len(uploaded_files)} suspect photos"
        }
    
    except Exception as e:
        raise HTTPException(500, f"Upload failed: {str(e)}")

@app.post("/api/run-pipeline")
async def run_pipeline(
    sketch_filename: str = Form(...),
    num_variations: int = Form(6),
    gender: str = Form("male"),
    top_k: int = Form(5)
):
    """Run the complete pipeline"""
    try:
        sketch_path = UPLOAD_DIR / sketch_filename
        
        if not sketch_path.exists():
            raise HTTPException(404, "Sketch file not found")
        
        # Create job ID
        job_id = datetime.now().strftime('%Y%m%d_%H%M%S')
        output_dir = RESULTS_DIR / job_id
        
        # Run pipeline
        print(f"\n🚀 Starting pipeline job: {job_id}")
        results = orchestrator.run_full_pipeline(
            sketch_path=str(sketch_path),
            database_photos_dir=str(DATABASE_DIR),
            output_dir=str(output_dir),
            num_variations=num_variations,
            gender=gender,
            top_k=top_k
        )
        
        # Add job ID to results
        results['job_id'] = job_id
        results['timestamp'] = datetime.now().isoformat()
        results['sketch_filename'] = sketch_filename   # for frontend image display
        
        return {
            "success": True,
            "job_id": job_id,
            "results": results,
            "message": "Pipeline completed successfully"
        }
    
    except Exception as e:
        raise HTTPException(500, f"Pipeline failed: {str(e)}")

@app.get("/api/results/{job_id}")
async def get_results(job_id: str):
    """Get results for a specific job"""
    try:
        results_file = RESULTS_DIR / job_id / "results.json"
        
        if not results_file.exists():
            raise HTTPException(404, "Results not found")
        
        with open(results_file, 'r') as f:
            results = json.load(f)
        
        return results
    
    except FileNotFoundError:
        raise HTTPException(404, "Results not found")
    except Exception as e:
        raise HTTPException(500, f"Failed to retrieve results: {str(e)}")

@app.get("/api/database/status")
async def database_status():
    """Get database status"""
    try:
        # Count image files
        image_files = list(DATABASE_DIR.glob("*.jpg")) + \
                     list(DATABASE_DIR.glob("*.png")) + \
                     list(DATABASE_DIR.glob("*.jpeg"))
        
        return {
            "success": True,
            "database_path": str(DATABASE_DIR),
            "num_photos": len(image_files),
            "photos": [f.name for f in image_files]
        }
    
    except Exception as e:
        raise HTTPException(500, f"Failed to get database status: {str(e)}")

@app.delete("/api/database/clear")
async def clear_database():
    """Clear all suspect photos from database"""
    try:
        image_files = list(DATABASE_DIR.glob("*.jpg")) + \
                     list(DATABASE_DIR.glob("*.png")) + \
                     list(DATABASE_DIR.glob("*.jpeg"))
        
        for file in image_files:
            file.unlink()
        
        return {
            "success": True,
            "message": f"Deleted {len(image_files)} photos from database"
        }
    
    except Exception as e:
        raise HTTPException(500, f"Failed to clear database: {str(e)}")

@app.get("/api/jobs")
async def list_jobs():
    """List all completed jobs"""
    try:
        jobs = []
        for job_dir in RESULTS_DIR.iterdir():
            if job_dir.is_dir():
                results_file = job_dir / "results.json"
                if results_file.exists():
                    with open(results_file, 'r') as f:
                        data = json.load(f)
                    jobs.append({
                        "job_id": job_dir.name,
                        "timestamp": data.get('timestamp', 'unknown'),
                        "num_faces": data.get('num_variations', 0),
                        "database_size": data.get('database_size', 0)
                    })
        
        # Sort by timestamp (newest first)
        jobs.sort(key=lambda x: x['timestamp'], reverse=True)
        
        return {
            "success": True,
            "total": len(jobs),
            "jobs": jobs
        }
    
    except Exception as e:
        raise HTTPException(500, f"Failed to list jobs: {str(e)}")

@app.get("/api/latest-result")
async def latest_result():
    """Return the most recent pipeline result for pre-loading the UI"""
    try:
        best_job = None
        best_time = None
        for job_dir in RESULTS_DIR.iterdir():
            if job_dir.is_dir():
                rf = job_dir / "results.json"
                if rf.exists():
                    mtime = rf.stat().st_mtime
                    if best_time is None or mtime > best_time:
                        best_time = mtime
                        best_job  = job_dir

        if best_job is None:
            return {"success": False, "message": "No results found"}

        with open(best_job / "results.json") as f:
            data = json.load(f)

        data['job_id'] = best_job.name
        # Extract just the sketch filename from the stored path
        sp = data.get('sketch_path', '')
        data['sketch_filename'] = Path(sp).name if sp else None

        return {"success": True, "job_id": best_job.name, "results": data}
    except Exception as e:
        raise HTTPException(500, f"Failed to get latest result: {str(e)}")

# ============================================================================
#  STARTUP / SHUTDOWN
# ============================================================================

@app.on_event("startup")
async def startup_event():
    """Initialize on startup"""
    print("\n" + "="*70)
    print("  🚀 Sketch-to-Face API Server Starting")
    print("="*70)
    print(f"  GPU Available: {orchestrator.has_gpu}")
    print(f"  Upload Directory: {UPLOAD_DIR}")
    print(f"  Database Directory: {DATABASE_DIR}")
    print(f"  Results Directory: {RESULTS_DIR}")
    print("="*70 + "\n")

@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup on shutdown"""
    print("\n🛑 API Server shutting down...")


if __name__ == "__main__":
    import uvicorn
    
    # Run server
    uvicorn.run(
        "api:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )
