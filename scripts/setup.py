"""
Complete setup script for OpenCheckAI
This will install all dependencies and download required models
"""

import os
import sys
import subprocess

def run_command(command, description):
    """Run a shell command and print status"""
    print(f"\n{'='*60}")
    print(f"{description}")
    print(f"{'='*60}")
    try:
        result = subprocess.run(command, shell=True, check=True, capture_output=True, text=True)
        print(result.stdout)
        print(f"✓ {description} - SUCCESS")
        return True
    except subprocess.CalledProcessError as e:
        print(f"✗ {description} - FAILED")
        print(e.stderr)
        return False

def main():
    print("\n" + "="*60)
    print("OpenCheckAI - Complete Setup Script")
    print("="*60)
    
    # Check Python version
    if sys.version_info < (3, 8):
        print("✗ Python 3.8 or higher is required")
        sys.exit(1)
    
    print(f"✓ Python {sys.version_info.major}.{sys.version_info.minor} detected")
    
    # Create necessary directories
    print("\nCreating directories...")
    directories = ["backend", "uploads", "reports", "corpus", "models", "scripts"]
    for directory in directories:
        os.makedirs(directory, exist_ok=True)
        print(f"  ✓ {directory}/")
    
    # Install Python dependencies
    if not run_command(
        "pip install -r backend/requirements.txt",
        "Installing Python dependencies"
    ):
        print("\n⚠ Some dependencies failed to install")
        print("You may need to install them manually")
    
    # Download models
    print("\n" + "="*60)
    print("Downloading AI models (this may take a few minutes)...")
    print("="*60)
    
    run_command(
        "python scripts/download_models.py",
        "Downloading transformer models"
    )
    
    # Download sentence transformer
    print("\nDownloading sentence transformer model...")
    try:
        from sentence_transformers import SentenceTransformer
        model = SentenceTransformer('all-MiniLM-L6-v2')
        print("✓ Sentence transformer downloaded")
    except Exception as e:
        print(f"✗ Error downloading sentence transformer: {e}")
    
    # Setup sample corpus
    print("\n" + "="*60)
    print("Setting up sample corpus")
    print("="*60)
    
    sample_texts = [
        ("sample_essay_1.txt", "The impact of climate change on global ecosystems is profound and far-reaching. Rising temperatures and changing precipitation patterns are altering habitats worldwide."),
        ("sample_essay_2.txt", "Artificial intelligence has transformed modern technology, enabling machines to perform tasks that previously required human intelligence, such as visual perception and decision-making."),
        ("sample_essay_3.txt", "The history of the Roman Empire spans over a millennium, beginning with the founding of Rome in 753 BC and ending with the fall of Constantinople in 1453 AD.")
    ]
    
    for filename, content in sample_texts:
        filepath = os.path.join("corpus", filename)
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)
        print(f"  ✓ Created {filename}")
    
    # Final summary
    print("\n" + "="*60)
    print("Setup Complete!")
    print("="*60)
    print("\nNext steps:")
    print("1. Start the backend: python scripts/start_backend.py")
    print("2. In a new terminal, start the frontend: npm install && npm run dev")
    print("3. Open http://localhost:3000 in your browser")
    print("\nFor testing:")
    print("- Run: python scripts/test_ai_detector.py")
    print("- Run: python scripts/test_plagiarism_detector.py")
    print("="*60 + "\n")

if __name__ == "__main__":
    main()
