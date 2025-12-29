"""
Configuration settings for OpenCheckAI backend
"""

import os
from typing import List

class Settings:
    # Server settings
    API_HOST: str = "0.0.0.0"
    API_PORT: int = 8000
    
    # CORS settings
    CORS_ORIGINS: List[str] = [
        "http://localhost:3000",
        "http://localhost:3001",
        "http://127.0.0.1:3000"
    ]
    
    # File upload settings
    MAX_UPLOAD_SIZE: int = 10 * 1024 * 1024  # 10 MB
    ALLOWED_EXTENSIONS: List[str] = [".pdf", ".docx", ".txt"]
    
    # Model settings
    AI_DETECTION_THRESHOLD: float = 0.7
    PLAGIARISM_THRESHOLD: float = 0.75
    
    # Directory settings
    UPLOAD_DIR: str = "uploads"
    REPORTS_DIR: str = "reports"
    CORPUS_DIR: str = "corpus"
    MODELS_DIR: str = "models"
    
    # Analysis settings
    MIN_TEXT_LENGTH: int = 50
    MIN_SENTENCE_LENGTH: int = 5
    
    def __init__(self):
        # Create necessary directories
        for directory in [self.UPLOAD_DIR, self.REPORTS_DIR, self.CORPUS_DIR, self.MODELS_DIR]:
            os.makedirs(directory, exist_ok=True)

settings = Settings()
