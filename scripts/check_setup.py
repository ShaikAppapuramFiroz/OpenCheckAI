#!/usr/bin/env python3
"""
Check if the system is properly set up and ready to run
"""

import sys
import os
from pathlib import Path
import subprocess

def check_python_packages():
    """Check if required Python packages are installed"""
    print("Checking Python packages...")
    required = [
        "fastapi",
        "uvicorn",
        "transformers",
        "torch",
        "scikit-learn",
        "sentence-transformers",
        "python-docx",
        "PyPDF2",
        "reportlab"
    ]
    
    missing = []
    for package in required:
        try:
            __import__(package.replace("-", "_"))
            print(f"  ✓ {package}")
        except ImportError:
            print(f"  ✗ {package} - MISSING")
            missing.append(package)
    
    return len(missing) == 0, missing

def check_models():
    """Check if AI models are downloaded"""
    print("\nChecking AI models...")
    models_dir = Path("backend/models")
    
    if not models_dir.exists():
        print("  ✗ Models directory not found")
        return False
    
    required_model_files = models_dir.glob("**/pytorch_model.bin")
    if list(required_model_files):
        print("  ✓ Models downloaded")
        return True
    else:
        print("  ✗ Models not found")
        return False

def check_corpus():
    """Check if corpus is set up"""
    print("\nChecking plagiarism corpus...")
    corpus_dir = Path("backend/corpus")
    
    if not corpus_dir.exists():
        print("  ✗ Corpus directory not found")
        return False
    
    corpus_files = list(corpus_dir.glob("*.txt"))
    if corpus_files:
        print(f"  ✓ Corpus set up ({len(corpus_files)} documents)")
        return True
    else:
        print("  ⚠ Corpus is empty (plagiarism detection will have limited functionality)")
        return True  # Not critical

def check_node_modules():
    """Check if Node.js dependencies are installed"""
    print("\nChecking Node.js dependencies...")
    node_modules = Path("node_modules")
    
    if node_modules.exists():
        print("  ✓ Node modules installed")
        return True
    else:
        print("  ✗ Node modules not found")
        return False

def check_env_file():
    """Check if environment file exists"""
    print("\nChecking environment configuration...")
    env_file = Path(".env.local")
    
    if env_file.exists():
        print("  ✓ Environment configured")
        return True
    else:
        print("  ⚠ .env.local not found (will use defaults)")
        return True  # Not critical

def main():
    """Run all checks"""
    print("=" * 60)
    print("OpenCheckAI - System Setup Check")
    print("=" * 60)
    print()
    
    all_checks = []
    
    # Run checks
    python_ok, missing = check_python_packages()
    all_checks.append(("Python packages", python_ok))
    
    models_ok = check_models()
    all_checks.append(("AI models", models_ok))
    
    corpus_ok = check_corpus()
    all_checks.append(("Corpus", corpus_ok))
    
    node_ok = check_node_modules()
    all_checks.append(("Node modules", node_ok))
    
    env_ok = check_env_file()
    all_checks.append(("Environment", env_ok))
    
    # Summary
    print("\n" + "=" * 60)
    print("Summary")
    print("=" * 60)
    
    failed_checks = [name for name, ok in all_checks if not ok]
    
    if not failed_checks:
        print("✓ All checks passed! System is ready to run.")
        print("\nTo start the application:")
        print("  npm run start:all")
        return 0
    else:
        print("✗ Some checks failed. Please fix the following:\n")
        
        if not python_ok:
            print("Python packages missing:")
            print("  Run: pip install -r backend/requirements.txt")
            for pkg in missing:
                print(f"    - {pkg}")
            print()
        
        if not models_ok:
            print("AI models not downloaded:")
            print("  Run: python scripts/download_models.py")
            print()
        
        if not node_ok:
            print("Node.js dependencies not installed:")
            print("  Run: npm install")
            print()
        
        print("Or run the automatic setup:")
        print("  npm run setup")
        
        return 1

if __name__ == "__main__":
    sys.exit(main())
