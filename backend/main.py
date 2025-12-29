from fastapi import FastAPI, File, UploadFile, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles
import os
import json
from datetime import datetime
from typing import Optional
import aiofiles

from ai_detector import AIDetector
from plagiarism_detector import PlagiarismDetector
from document_processor import DocumentProcessor
from report_generator import ReportGenerator
from config import settings
from utils import generate_report_id, sanitize_filename

app = FastAPI(title="OpenCheckAI API", version="1.0.0")

# CORS middleware for Next.js frontend
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs("uploads", exist_ok=True)
os.makedirs("reports", exist_ok=True)
os.makedirs("corpus", exist_ok=True)

# Initialize components
ai_detector = AIDetector()
plagiarism_detector = PlagiarismDetector()
document_processor = DocumentProcessor()
report_generator = ReportGenerator()

# Serve static files (reports)
if os.path.exists("reports"):
    app.mount("/reports", StaticFiles(directory="reports"), name="reports")

@app.get("/")
async def root():
    return {
        "message": "OpenCheckAI API",
        "version": "1.0.0",
        "status": "operational"
    }

@app.get("/health")
async def health_check():
    return {
        "status": "healthy",
        "ai_detector": ai_detector.is_ready(),
        "plagiarism_detector": plagiarism_detector.is_ready(),
        "timestamp": datetime.now().isoformat()
    }

@app.post("/analyze")
async def analyze_document(
    file: UploadFile = File(...),
    student_name: Optional[str] = None,
    include_ai_check: bool = True,
    include_plagiarism_check: bool = True
):
    """
    Main endpoint to analyze a document for AI content and plagiarism
    """
    try:
        if not file.filename:
            raise HTTPException(status_code=400, detail="No filename provided")
        
        print(f"[v0] Received file: {file.filename}")
        
        # Sanitize filename
        safe_filename = sanitize_filename(file.filename)
        
        # Save uploaded file
        file_path = os.path.join(settings.UPLOAD_DIR, safe_filename)
        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()
            await out_file.write(content)
        
        print(f"[v0] File saved to: {file_path}")
        
        # Extract text from document
        text = document_processor.extract_text(file_path)
        print(f"[v0] Extracted {len(text)} characters")
        
        if not text or len(text.strip()) < settings.MIN_TEXT_LENGTH:
            os.remove(file_path)
            raise HTTPException(
                status_code=400,
                detail="Document text is too short or empty"
            )
        
        # Initialize results
        report_id = generate_report_id()
        results = {
            "report_id": report_id,
            "filename": file.filename,
            "student_name": student_name or "Anonymous",
            "submission_date": datetime.now().isoformat(),
            "word_count": len(text.split()),
            "character_count": len(text),
            "full_text": text
        }
        
        # AI Detection
        if include_ai_check:
            print(f"[v0] Running AI detection...")
            ai_results = ai_detector.analyze(text)
            results["ai_detection"] = ai_results
            print(f"[v0] AI detection complete: {ai_results['overall_ai_probability']}%")
        
        # Plagiarism Detection
        if include_plagiarism_check:
            print(f"[v0] Running plagiarism detection...")
            plag_results = plagiarism_detector.analyze(text)
            results["plagiarism_detection"] = plag_results
            print(f"[v0] Plagiarism detection complete: {plag_results['overall_plagiarism_percentage']}%")
        
        # Save results to JSON
        results_path = os.path.join(settings.REPORTS_DIR, f"{report_id}.json")
        async with aiofiles.open(results_path, 'w') as f:
            await f.write(json.dumps(results, indent=2))
        
        print(f"[v0] Results saved to: {results_path}")
        
        # Clean up uploaded file
        os.remove(file_path)
        
        return results
        
    except HTTPException:
        raise
    except Exception as e:
        print(f"[v0] Error: {str(e)}")
        raise HTTPException(status_code=500, detail=str(e))

@app.get("/report/{report_id}")
async def get_report(report_id: str):
    """
    Get analysis results by report ID
    """
    try:
        results_path = os.path.join(settings.REPORTS_DIR, f"{report_id}.json")
        
        if not os.path.exists(results_path):
            raise HTTPException(status_code=404, detail="Report not found")
        
        async with aiofiles.open(results_path, 'r') as f:
            content = await f.read()
            results = json.loads(content)
        
        return results
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/generate-report/{report_id}")
async def generate_pdf_report(report_id: str):
    """
    Generate a PDF report from analysis results
    """
    try:
        results_path = os.path.join(settings.REPORTS_DIR, f"{report_id}.json")
        
        if not os.path.exists(results_path):
            raise HTTPException(status_code=404, detail="Report not found")
        
        # Load results
        async with aiofiles.open(results_path, 'r') as f:
            content = await f.read()
            results = json.loads(content)
        
        # Generate PDF
        pdf_path = report_generator.generate_pdf(results, report_id)
        
        return FileResponse(
            pdf_path,
            media_type="application/pdf",
            filename=f"OpenCheckAI_Report_{report_id}.pdf"
        )
        
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/upload-corpus")
async def upload_corpus_document(file: UploadFile = File(...)):
    """
    Upload documents to the reference corpus for plagiarism detection
    """
    try:
        safe_filename = sanitize_filename(file.filename or "corpus_doc.txt")
        file_path = os.path.join(settings.CORPUS_DIR, safe_filename)
        
        async with aiofiles.open(file_path, 'wb') as out_file:
            content = await file.read()
            await out_file.write(content)
        
        # Extract and index text
        text = document_processor.extract_text(file_path)
        plagiarism_detector.add_to_corpus(file.filename or safe_filename, text)
        
        return {
            "message": "Document added to corpus",
            "filename": file.filename,
            "corpus_size": plagiarism_detector.get_corpus_size()
        }
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

if __name__ == "__main__":
    import uvicorn
    print("🚀 Starting OpenCheckAI Backend Server...")
    print("📍 Server running at: http://localhost:8000")
    print("📖 API Documentation: http://localhost:8000/docs")
    uvicorn.run(app, host="0.0.0.0", port=8000, log_level="info")
