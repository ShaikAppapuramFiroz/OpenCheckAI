"""
Utility functions for OpenCheckAI backend
"""

import hashlib
from datetime import datetime
from typing import Optional
import re

def generate_report_id() -> str:
    """Generate a unique report ID"""
    timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
    random_suffix = hashlib.md5(str(datetime.now()).encode()).hexdigest()[:8]
    return f"report_{timestamp}_{random_suffix}"

def sanitize_filename(filename: str) -> str:
    """Sanitize filename to prevent security issues"""
    # Remove any directory traversal attempts
    filename = filename.replace('../', '').replace('..\\', '')
    # Keep only alphanumeric, dash, underscore, and period
    filename = re.sub(r'[^a-zA-Z0-9._-]', '_', filename)
    return filename

def format_percentage(value: float) -> str:
    """Format percentage with 2 decimal places"""
    return f"{value:.2f}%"

def get_file_extension(filename: str) -> str:
    """Get file extension from filename"""
    return '.' + filename.split('.')[-1].lower() if '.' in filename else ''

def truncate_text(text: str, max_length: int = 200) -> str:
    """Truncate text to specified length"""
    if len(text) <= max_length:
        return text
    return text[:max_length] + "..."

def calculate_reading_time(word_count: int, wpm: int = 200) -> int:
    """Calculate estimated reading time in minutes"""
    return max(1, word_count // wpm)

def get_verdict_color(verdict: str) -> str:
    """Get color code for verdict"""
    colors = {
        "Human": "#10b981",  # green
        "Mixed": "#f59e0b",  # amber
        "AI-Generated": "#ef4444"  # red
    }
    return colors.get(verdict, "#6b7280")

def format_timestamp(timestamp: str) -> str:
    """Format ISO timestamp to readable format"""
    try:
        dt = datetime.fromisoformat(timestamp)
        return dt.strftime("%B %d, %Y at %I:%M %p")
    except:
        return timestamp
