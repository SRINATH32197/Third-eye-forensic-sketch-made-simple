"""
Test script to verify complete setup
"""

import sys
from pathlib import Path

def test_imports():
    """Test all required imports"""
    print("\n🔍 Testing imports...")
    
    tests = {
        "PyTorch": lambda: __import__("torch"),
        "Diffusers": lambda: __import__("diffusers"),
        "Transformers": lambda: __import__("transformers"),
        "ControlNet Aux": lambda: __import__("controlnet_aux"),
        "InsightFace": lambda: __import__("insightface"),
        "FAISS": lambda: __import__("faiss"),
        "FastAPI": lambda: __import__("fastapi"),
        "Uvicorn": lambda: __import__("uvicorn"),
        "PIL": lambda: __import__("PIL"),
        "OpenCV": lambda: __import__("cv2"),
    }
    
    passed = 0
    failed = []
    
    for name, test_func in tests.items():
        try:
            test_func()
            print(f"  ✅ {name}")
            passed += 1
        except ImportError as e:
            print(f"  ❌ {name} - {e}")
            failed.append(name)
    
    print(f"\n📊 Results: {passed}/{len(tests)} passed")
    
    if failed:
        print(f"\n⚠️  Failed imports: {', '.join(failed)}")
        print("   Run: pip install -r requirements.txt")
        return False
    
    return True

def test_gpu():
    """Test GPU availability"""
    print("\n🎮 Testing GPU...")
    
    try:
        import torch
        if torch.cuda.is_available():
            gpu_name = torch.cuda.get_device_name(0)
            gpu_mem = torch.cuda.get_device_properties(0).total_memory / 1e9
            print(f"  ✅ GPU: {gpu_name}")
            print(f"  💾 VRAM: {gpu_mem:.1f} GB")
            return True
        else:
            print("  ⚠️  No GPU detected - will use CPU (slow)")
            return False
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

def test_directories():
    """Test required directories"""
    print("\n📁 Testing directories...")
    
    dirs = [
        "uploads",
        "database/images",
        "results",
        "static"
    ]
    
    for dir_path in dirs:
        path = Path(dir_path)
        if path.exists():
            print(f"  ✅ {dir_path}")
        else:
            path.mkdir(parents=True, exist_ok=True)
            print(f"  ⚡ Created: {dir_path}")
    
    return True

def test_files():
    """Test required files"""
    print("\n📄 Testing files...")
    
    required_files = [
        "orchestrator.py",
        "api.py",
        "sketch_local.py",
        "static/index.html",
        "requirements.txt"
    ]
    
    all_exist = True
    for file_path in required_files:
        path = Path(file_path)
        if path.exists():
            print(f"  ✅ {file_path}")
        else:
            print(f"  ❌ Missing: {file_path}")
            all_exist = False
    
    return all_exist

def test_api():
    """Test if API can start"""
    print("\n🌐 Testing API...")
    
    try:
        from fastapi import FastAPI
        from uvicorn import Config
        
        print("  ✅ FastAPI ready")
        print("  ℹ️  Start with: python api.py")
        print("  ℹ️  Then visit: http://localhost:8000/static/index.html")
        return True
    except Exception as e:
        print(f"  ❌ Error: {e}")
        return False

def main():
    print("="*70)
    print("  🚀 Sketch-to-Face Setup Verification")
    print("="*70)
    
    results = {
        "Imports": test_imports(),
        "GPU": test_gpu(),
        "Directories": test_directories(),
        "Files": test_files(),
        "API": test_api()
    }
    
    print("\n" + "="*70)
    print("  📊 SUMMARY")
    print("="*70)
    
    for name, passed in results.items():
        status = "✅ PASS" if passed else "❌ FAIL"
        print(f"  {status} - {name}")
    
    all_passed = all(results.values())
    
    if all_passed:
        print("\n✅ All tests passed! You're ready to go!")
        print("\n🚀 Next steps:")
        print("   1. Start API: python api.py")
        print("   2. Open browser: http://localhost:8000/static/index.html")
        print("   3. Upload sketch & suspects")
        print("   4. Run pipeline!")
    else:
        print("\n⚠️  Some tests failed. Please fix the issues above.")
        print("   See SETUP_GUIDE.md for help")
    
    print("="*70 + "\n")

if __name__ == "__main__":
    main()
