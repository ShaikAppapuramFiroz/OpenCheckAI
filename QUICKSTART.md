# OpenCheckAI - Quick Start Guide

Get OpenCheckAI up and running in under 5 minutes!

## Prerequisites

- Python 3.8 or higher
- Node.js 16 or higher
- pip (Python package manager)
- npm (Node package manager)

## Installation

### Step 1: Install Python Dependencies

```bash
pip install -r backend/requirements.txt
```

This installs:
- FastAPI (web framework)
- Transformers (AI models)
- Sentence-transformers (embeddings)
- PyTorch (deep learning)
- Scikit-learn (ML algorithms)
- ReportLab (PDF generation)
- And more...

### Step 2: Download AI Models

```bash
python scripts/download_models.py
```

This downloads the RoBERTa model for AI detection. The first run may take a few minutes.

### Step 3: Setup Reference Corpus

```bash
python scripts/setup_corpus.py
```

This creates sample documents for plagiarism detection testing.

### Step 4: Install Frontend Dependencies

```bash
npm install
```

## Running the Application

### Start Backend (Terminal 1)

```bash
python scripts/start_backend.py
```

The backend API will start on `http://localhost:8000`
- API docs available at `http://localhost:8000/docs`
- Health check at `http://localhost:8000/health`

### Start Frontend (Terminal 2)

```bash
npm run dev
```

The frontend will start on `http://localhost:3000`

## Testing the System

### Test AI Detection

```bash
python scripts/test_ai_detector.py
```

This tests the AI detection engine with sample human and AI-generated texts.

### Test Plagiarism Detection

```bash
python scripts/test_plagiarism_detector.py
```

This tests the plagiarism detection engine against the corpus.

### Test Full Backend API

```bash
python scripts/test_backend.py
```

This performs end-to-end API testing with sample documents.

## Using the Application

1. Open `http://localhost:3000` in your browser
2. Enter a student name (optional)
3. Upload a document (PDF, DOCX, or TXT)
4. Click "Analyze Document"
5. View results with:
   - AI detection percentage and verdict
   - Plagiarism percentage and sources
   - Sentence-level highlighting
   - Detailed metrics
6. Download PDF report

## Sample Test Documents

Create test documents in the project root:

**test_human.txt** (Expected: Low AI detection)
```
I went to the park yesterday and saw this really cool dog. It was like a golden 
retriever or something. The owner said his name was Max. I played with him for 
a bit and he was super friendly! Made my day honestly.
```

**test_ai.txt** (Expected: High AI detection)
```
The implementation of advanced algorithms in modern computational systems demonstrates 
significant capabilities in processing complex datasets. Furthermore, the integration 
of machine learning methodologies facilitates enhanced predictive analytics and 
decision-making frameworks across various domains.
```

## API Endpoints

### Health Check
```bash
curl http://localhost:8000/health
```

### Analyze Document
```bash
curl -X POST http://localhost:8000/analyze \
  -F "file=@test_document.pdf" \
  -F "student_name=John Doe" \
  -F "include_ai_check=true" \
  -F "include_plagiarism_check=true"
```

### Generate PDF Report
```bash
curl -X POST http://localhost:8000/generate-report/{report_id} \
  --output report.pdf
```

### Upload to Corpus
```bash
curl -X POST http://localhost:8000/upload-corpus \
  -F "file=@reference_document.txt"
```

## Troubleshooting

### Backend won't start
- Ensure all Python dependencies are installed
- Check that ports 8000 is not in use
- Run `python scripts/download_models.py` again

### Frontend won't start
- Run `npm install` again
- Check that port 3000 is not in use
- Clear npm cache: `npm cache clean --force`

### Models not loading
- Ensure you have enough disk space (models are ~500MB)
- Check internet connection for initial download
- Try downloading models manually from HuggingFace

### Low accuracy results
- Add more documents to the corpus for better plagiarism detection
- The AI detector works better with longer texts (100+ words)
- Fine-tune thresholds in `backend/config.py`

## Adding Custom Corpus Documents

Add your own reference documents to the `corpus/` directory:

```bash
# Add a document
cp my_reference.pdf corpus/
python -c "from backend.document_processor import DocumentProcessor; dp = DocumentProcessor(); print(dp.extract_text('corpus/my_reference.pdf'))" > corpus/my_reference.txt

# Or via API
curl -X POST http://localhost:8000/upload-corpus -F "file=@my_reference.pdf"
```

## Configuration

Edit `backend/config.py` to customize:

- **AI_DETECTION_THRESHOLD**: Default 0.7 (sentences above this are marked AI)
- **PLAGIARISM_THRESHOLD**: Default 0.75 (sentences above this are marked plagiarized)
- **MAX_UPLOAD_SIZE**: Default 10MB
- **MIN_TEXT_LENGTH**: Minimum characters required for analysis

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Check [DEPLOYMENT.md](DEPLOYMENT.md) for production deployment
- Explore the API docs at `http://localhost:8000/docs`
- Customize the UI in `app/` and `components/`
- Add more sophisticated AI models in `backend/ai_detector.py`

## Support

If you encounter issues:
1. Check the console logs in both terminals
2. Verify all dependencies are installed
3. Ensure models are downloaded
4. Check that both servers are running

## Quick Reference

| Command | Purpose |
|---------|---------|
| `python scripts/start_backend.py` | Start API server |
| `npm run dev` | Start frontend |
| `python scripts/test_ai_detector.py` | Test AI detection |
| `python scripts/test_plagiarism_detector.py` | Test plagiarism |
| `python scripts/setup_corpus.py` | Setup reference corpus |

**Congratulations!** You're now ready to use OpenCheckAI for academic integrity detection.
```

```python file="" isHidden
