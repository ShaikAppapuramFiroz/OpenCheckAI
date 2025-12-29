"""
Script to download and cache AI detection models
Run this once before using the system
"""

import torch
from transformers import AutoTokenizer, AutoModelForSequenceClassification
import os

def download_models():
    print("=" * 60)
    print("OpenCheckAI - Model Download Script")
    print("=" * 60)
    print()
    
    # Create models directory
    os.makedirs("models", exist_ok=True)
    
    print("Downloading RoBERTa base model...")
    try:
        tokenizer = AutoTokenizer.from_pretrained("roberta-base")
        model = AutoModelForSequenceClassification.from_pretrained(
            "roberta-base",
            num_labels=2
        )
        
        # Save locally
        tokenizer.save_pretrained("models/roberta-base")
        model.save_pretrained("models/roberta-base")
        
        print("✓ RoBERTa model downloaded successfully")
    except Exception as e:
        print(f"✗ Error downloading RoBERTa: {e}")
    
    print()
    print("=" * 60)
    print("Model download complete!")
    print("You can now run the main application.")
    print("=" * 60)

if __name__ == "__main__":
    download_models()
