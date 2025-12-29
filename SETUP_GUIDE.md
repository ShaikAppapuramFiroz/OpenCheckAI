# OpenCheckAI - Complete Setup Guide

## Prerequisites

- Python 3.8 or higher
- Node.js 18 or higher
- pip (Python package manager)
- npm (Node package manager)

## Quick Start (Automated)

### 1. Run Complete Setup

```bash
# This will install all dependencies and download required models
python scripts/setup.py
```

### 2. Start the Backend Server

```bash
python scripts/start_backend.py
```

The backend will start on `http://localhost:8000`

### 3. Start the Frontend (In a New Terminal)

```bash
npm install
npm run dev
```

The frontend will start on `http://localhost:3000`

### 4. Open Your Browser

Navigate to `http://localhost:3000` and start analyzing documents!

## Manual Setup (If Automated Setup Fails)

### Backend Setup

```bash
# Install Python dependencies
pip install -r backend/requirements.txt

# Download AI models (this may take a few minutes)
python scripts/download_models.py

# Setup plagiarism corpus (optional but recommended)
python scripts/setup_corpus.py
```

### Frontend Setup

```bash
# Install Node dependencies
npm install
```

## Testing the System

### Test AI Detection

```bash
python scripts/test_ai_detector.py
```

### Test Plagiarism Detection

```bash
python scripts/test_plagiarism_detector.py
```

### Test Full Backend

```bash
# Make sure backend is running first
python scripts/test_backend.py
```

## Using the System

1. **Upload a Document**
   - Click "Start Analysis" or scroll to the upload section
   - Drag and drop a file or click to browse
   - Supported formats: PDF, DOCX, TXT

2. **Wait for Analysis**
   - The system automatically runs both AI detection and plagiarism checking
   - Analysis typically takes 10-30 seconds depending on document length

3. **View Results**
   - See overall scores and verdicts
   - Review sentence-level highlighting
   - Download detailed PDF report

## Troubleshooting

### Backend Not Starting

**Issue:** Port 8000 already in use
```bash
# Find and kill the process using port 8000
lsof -ti:8000 | xargs kill -9
```

**Issue:** Missing dependencies
```bash
pip install --upgrade -r backend/requirements.txt
```

### Frontend Connection Errors

**Issue:** "Backend server is not running"
- Ensure backend is started: `python scripts/start_backend.py`
- Check backend is accessible: Open `http://localhost:8000/health` in browser
- Should see: `{"status":"healthy"}`

**Issue:** CORS errors
- The backend is configured to accept requests from `localhost:3000`
- If using a different port, update `backend/main.py` CORS settings

### Model Download Issues

**Issue:** Slow download speeds
- Models are downloaded from HuggingFace and may take time on slower connections
- Total download size is approximately 500MB-1GB

**Issue:** Download fails
```bash
# Try downloading specific models manually
python -c "from transformers import AutoTokenizer, AutoModelForSequenceClassification; AutoTokenizer.from_pretrained('roberta-base'); AutoModelForSequenceClassification.from_pretrained('roberta-base')"
```

### Analysis Errors

**Issue:** "Text extraction failed"
- Ensure document is not password-protected
- Try converting PDF to a different format
- Check file is not corrupted

**Issue:** Low accuracy results
- AI detection works best with longer texts (100+ words)
- Plagiarism detection requires a populated corpus
- Add more reference documents: `python scripts/setup_corpus.py`

## System Architecture

```
OpenCheckAI/
├── backend/              # FastAPI backend
│   ├── main.py          # API endpoints
│   ├── ai_detector.py   # AI detection engine
│   ├── plagiarism_detector.py  # Plagiarism engine
│   ├── document_processor.py   # File processing
│   └── report_generator.py     # PDF reports
├── app/                 # Next.js frontend
│   ├── page.tsx        # Homepage
│   └── results/        # Results pages
├── components/          # React components
├── scripts/            # Setup and test scripts
└── data/               # Models and corpus storage
```

## API Endpoints

- `GET /health` - Health check
- `POST /analyze` - Analyze document
- `GET /report/{id}` - Get report JSON
- `GET /report/{id}/pdf` - Download PDF report

## Performance Tips

1. **First Analysis Takes Longer**
   - Models load into memory on first use
   - Subsequent analyses are faster

2. **Large Documents**
   - Documents over 10,000 words may take longer
   - Consider splitting very large documents

3. **Concurrent Analysis**
   - Backend can handle multiple requests
   - Each analysis runs independently

## Security Notes

- This is a development setup
- For production deployment:
  - Use environment variables for configuration
  - Enable HTTPS
  - Add authentication
  - Configure proper CORS settings
  - Use production-grade database for reports

## Need Help?

- Check the main README.md for more information
- Review test scripts for usage examples
- Check backend logs for detailed error messages

---

Built with FastAPI, Next.js, and HuggingFace Transformers
