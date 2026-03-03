"""
Simple Demo API for testing the React UI
Works without InsightFace - returns mock data
"""

from fastapi import FastAPI, File, UploadFile, Form, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from pathlib import Path
import shutil
import json
from datetime import datetime
from typing import List
import random

app = FastAPI(title="Sketch-to-Face API (Demo Mode)")

# Enable CORS
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Setup directories
BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
DATABASE_DIR = BASE_DIR / "database" / "images"
RESULTS_DIR = BASE_DIR / "results"
STATIC_DIR = BASE_DIR / "static"

UPLOAD_DIR.mkdir(exist_ok=True)
DATABASE_DIR.mkdir(parents=True, exist_ok=True)
RESULTS_DIR.mkdir(exist_ok=True)

# Mount static files
app.mount("/uploads", StaticFiles(directory=UPLOAD_DIR), name="uploads")
app.mount("/database", StaticFiles(directory=DATABASE_DIR), name="database")
app.mount("/results", StaticFiles(directory=RESULTS_DIR), name="results")
if STATIC_DIR.exists():
    app.mount("/static", StaticFiles(directory=STATIC_DIR, html=True), name="static")

@app.get("/")
def read_root():
    return {
        "message": "Sketch-to-Face Matching API (Demo Mode)",
        "version": "1.0.0-demo",
        "status": "ready",
        "mode": "DEMO - Mock data only (InsightFace not installed)",
        "docs": "/docs"
    }

@app.get("/api/health")
def health_check():
    return {"status": "healthy", "mode": "demo"}

@app.post("/api/upload-sketch")
async def upload_sketch(file: UploadFile = File(...)):
    """Upload a sketch image"""
    try:
        # Validate file type
        if not file.content_type.startswith("image/"):
            raise HTTPException(400, "File must be an image")
        
        # Save file
        file_path = UPLOAD_DIR / file.filename
        with file_path.open("wb") as buffer:
            shutil.copyfileobj(file.file, buffer)
        
        return {
            "success": True,
            "filename": file.filename,
            "path": str(file_path),
            "message": "Sketch uploaded successfully"
        }
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/api/upload-suspects")
async def upload_suspects(files: List[UploadFile] = File(...)):
    """Upload suspect photos"""
    try:
        uploaded = []
        for file in files:
            if file.content_type.startswith("image/"):
                file_path = DATABASE_DIR / file.filename
                with file_path.open("wb") as buffer:
                    shutil.copyfileobj(file.file, buffer)
                uploaded.append(file.filename)
        
        return {
            "success": True,
            "uploaded": len(uploaded),
            "files": uploaded,
            "message": f"Uploaded {len(uploaded)} suspect photos"
        }
    except Exception as e:
        raise HTTPException(500, str(e))

@app.post("/api/run-pipeline")
async def run_pipeline(
    sketch_filename: str = Form(...),
    num_variations: int = Form(4),
    gender: str = Form("male"),
    top_k: int = Form(5)
):
    """
    DEMO MODE: Returns mock results
    In production, this would run the actual AI pipeline
    """
    try:
        job_id = f"demo_{datetime.now().strftime('%Y%m%d_%H%M%S')}"
        
        # Get database files
        db_files = list(DATABASE_DIR.glob("*.*"))
        
        if len(db_files) == 0:
            raise HTTPException(400, "No suspect photos in database")

        # Create job directory
        job_dir = RESULTS_DIR / job_id
        job_dir.mkdir(exist_ok=True)
        
        # Create mock results
        results = {
            "job_id": job_id,
            "status": "completed_demo",
            "mode": "DEMO - Mock data",
            "sketch": sketch_filename,
            "gender": gender,
            "num_variations": num_variations,
            "database_size": len(db_files),
            "top_k": top_k,
            "all_matches": []
        }
        
        # Generate mock matches for each "generated face"
        for i in range(num_variations):
            # Randomly select suspect files for matches
            # We also pick one to serve as the "generated face" placeholder for the demo
            selected = random.sample(db_files, min(top_k + 1, len(db_files)))
            
            # Use the first one as the "generated face" and copy it to results dir
            generated_img_source = selected[0]
            generated_img_name = f"generated_face_{i+1}.jpg"
            shutil.copy(generated_img_source, job_dir / generated_img_name)
            
            # The rest are matches
            match_candidates = selected[1:] if len(selected) > 1 else selected
            
            matches = []
            for rank, suspect_file in enumerate(match_candidates, 1):
                # Generate realistic similarity scores
                similarity = random.uniform(50, 95) if rank == 1 else random.uniform(40, 80)
                matches.append({
                    "rank": rank,
                    "filename": suspect_file.name,
                    "similarity": round(similarity, 2),
                    "distance": round((100 - similarity) / 100, 4)
                })
            
            matches.sort(key=lambda x: x['similarity'], reverse=True)
            
            # Recalculate ranks after sort
            for r, m in enumerate(matches, 1):
                m['rank'] = r
            
            results["all_matches"].append({
                "generated_face": generated_img_name,
                "matches": matches
            })
        
        # Save results
        with (job_dir / "results.json").open("w") as f:
            json.dump(results, f, indent=2)
        
        return {"success": True, "job_id": job_id, "results": results}
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(500, str(e))

@app.get("/api/results/{job_id}")
def get_results(job_id: str):
    """Get results for a specific job"""
    result_file = RESULTS_DIR / job_id / "results.json"
    
    if not result_file.exists():
        raise HTTPException(404, "Results not found")
    
    with result_file.open() as f:
        results = json.load(f)
    
    return results

@app.get("/api/database/status")
def database_status():
    """Get database status"""
    files = list(DATABASE_DIR.glob("*.*"))
    return {
        "total_suspects": len(files),
        "files": [f.name for f in files]
    }

@app.delete("/api/database/clear")
def clear_database():
    """Clear all suspects from database"""
    count = 0
    for file in DATABASE_DIR.glob("*.*"):
        file.unlink()
        count += 1
    
    return {
        "success": True,
        "deleted": count,
        "message": f"Deleted {count} files"
    }

@app.get("/api/jobs")
def list_jobs():
    """List all completed jobs"""
    jobs = []
    for job_dir in RESULTS_DIR.iterdir():
        if job_dir.is_dir():
            result_file = job_dir / "results.json"
            if result_file.exists():
                with result_file.open() as f:
                    data = json.load(f)
                    jobs.append({
                        "job_id": job_dir.name,
                        "created": datetime.fromtimestamp(result_file.stat().st_mtime).isoformat(),
                        "status": data.get("status"),
                        "database_size": data.get("database_size")
                    })
    
    jobs.sort(key=lambda x: x["created"], reverse=True)
    return {"jobs": jobs, "total": len(jobs)}

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting Demo API Server...")
    print("📍 API: http://localhost:8000")
    print("📚 Docs: http://localhost:8000/docs")
    print("🎨 React UI: http://localhost:5173")
    print("")
    print("⚠️  DEMO MODE - Returns mock data (InsightFace not installed)")
    print("")
    uvicorn.run(app, host="0.0.0.0", port=8000)
