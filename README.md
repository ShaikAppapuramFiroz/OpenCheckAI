# OpenCheckAI - AI Content & Plagiarism Detection System

![OpenCheckAI](https://img.shields.io/badge/OpenCheckAI-v1.0.0-blue)
![License](https://img.shields.io/badge/license-MIT-green)
![Python](https://img.shields.io/badge/python-3.9+-blue)
![Next.js](https://img.shields.io/badge/next.js-16.0-black)

**OpenCheckAI** is a complete, open-source alternative to Turnitin for detecting AI-generated content and plagiarism in academic submissions. Built with FastAPI, Next.js, and HuggingFace Transformers.

## Features

- **AI Content Detection**
  - RoBERTa-based transformer model
  - Perplexity, burstiness, and entropy analysis
  - Sentence-level highlighting
  - Percentage-based scoring

- **Plagiarism Detection**
  - TF-IDF + Cosine Similarity
  - Sentence-BERT embeddings
  - Shingling + Jaccard similarity
  - Source attribution and matching

- **File Support**
  - PDF, DOCX, and TXT uploads
  - Automatic text extraction
  - Multiple file format handling

- **Reporting**
  - Detailed analysis reports
  - Downloadable PDF reports
  - Visual metrics and charts
  - Sentence-level evidence

- **100% Free & Open Source**
  - No API costs
  - Self-hosted
  - Models run locally
  - Full transparency

## Technology Stack

### Backend
- Python 3.9+
- FastAPI
- PyTorch
- HuggingFace Transformers
- Sentence-Transformers
- scikit-learn
- ReportLab

### Frontend
- Next.js 16
- React 19
- TypeScript
- Tailwind CSS
- shadcn/ui

## Project Structure

```
OpenCheckAI/
├── backend/
│   ├── main.py                    # FastAPI application
│   ├── ai_detector.py            # AI detection engine
│   ├── plagiarism_detector.py    # Plagiarism detection engine
│   ├── document_processor.py     # Document text extraction
│   ├── report_generator.py       # PDF report generation
│   ├── config.py                 # Configuration settings
│   ├── models.py                 # Pydantic models
│   ├── utils.py                  # Utility functions
│   └── requirements.txt          # Python dependencies
├── scripts/
│   ├── download_models.py        # Download ML models
│   ├── setup_corpus.py           # Setup reference corpus
│   ├── start_backend.py          # Start backend server
│   ├── test_ai_detector.py       # Test AI detector
│   ├── test_plagiarism_detector.py
│   └── test_backend.py           # Test API endpoints
├── app/
│   ├── page.tsx                  # Main landing page
│   ├── globals.css               # Global styles
│   └── results/[reportId]/       # Results page
├── components/
│   ├── file-upload.tsx           # Upload component
│   ├── results-view.tsx          # Results display
│   └── feature-cards.tsx         # Feature cards
├── corpus/                        # Reference documents
├── uploads/                       # Temporary uploads
├── reports/                       # Generated reports
└── models/                        # Cached ML models
```

## Installation & Setup

### Prerequisites

- Python 3.9 or higher
- Node.js 18 or higher
- 4GB+ RAM (for running ML models)
- 2GB+ disk space (for models)

### Step 1: Clone the Repository

```bash
git clone https://github.com/yourusername/opench eckAI.git
cd openCheckAI
```

### Step 2: Backend Setup

1. Create a virtual environment:
```bash
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate
```

2. Install Python dependencies:
```bash
pip install -r backend/requirements.txt
```

3. Download ML models (run once):
```bash
python scripts/download_models.py
```

4. Setup reference corpus (optional):
```bash
python scripts/setup_corpus.py
```

### Step 3: Frontend Setup

1. Install Node.js dependencies:
```bash
npm install
```

2. Run the development server:
```bash
npm run dev
```

### Step 4: Start Backend Server

In a separate terminal:
```bash
python scripts/start_backend.py
```

The backend API will be available at `http://localhost:8000`

### Step 5: Access the Application

Open your browser and navigate to:
```
http://localhost:3000
```

## Usage Guide

### Basic Usage

1. **Upload Document**
   - Click "Start Analysis" or scroll to upload section
   - Enter student name (optional)
   - Drag & drop or select file (PDF, DOCX, or TXT)
   - Click "Analyze Document"

2. **View Results**
   - Wait for analysis to complete (30-60 seconds)
   - Review AI detection score and verdict
   - Check plagiarism percentage and sources
   - View highlighted sentences

3. **Download Report**
   - Click "Download PDF" button
   - Save comprehensive analysis report
   - Share with students or faculty

### Advanced Usage

#### Adding Documents to Corpus

To improve plagiarism detection, add reference documents:

1. Use the `/upload-corpus` endpoint:
```bash
curl -X POST http://localhost:8000/upload-corpus \
  -F "file=@path/to/document.pdf"
```

2. Or add files directly to the `corpus/` directory and restart the backend

#### Testing Components

Test the AI detector:
```bash
python scripts/test_ai_detector.py
```

Test the plagiarism detector:
```bash
python scripts/test_plagiarism_detector.py
```

Test the backend API:
```bash
python scripts/test_backend.py
```

## API Documentation

### Endpoints

#### `GET /health`
Check system health and component status

**Response:**
```json
{
  "status": "healthy",
  "ai_detector": true,
  "plagiarism_detector": true,
  "timestamp": "2025-01-15T10:30:00"
}
```

#### `POST /analyze`
Analyze a document for AI content and plagiarism

**Parameters:**
- `file` (required): Document file (PDF, DOCX, or TXT)
- `student_name` (optional): Name of the student
- `include_ai_check` (optional): Enable AI detection (default: true)
- `include_plagiarism_check` (optional): Enable plagiarism detection (default: true)

**Response:**
```json
{
  "report_id": "report_20250115_103000_abc123",
  "filename": "essay.pdf",
  "student_name": "John Doe",
  "submission_date": "2025-01-15T10:30:00",
  "word_count": 500,
  "ai_detection": {
    "overall_ai_probability": 75.5,
    "verdict": "Mixed",
    "metrics": { ... },
    "sentence_analysis": [ ... ]
  },
  "plagiarism_detection": {
    "overall_plagiarism_percentage": 15.2,
    "sources_found": 2,
    "matches": [ ... ]
  }
}
```

#### `POST /generate-report/{report_id}`
Generate and download PDF report

**Returns:** PDF file

#### `POST /upload-corpus`
Add document to reference corpus

**Parameters:**
- `file` (required): Reference document

#### `POST /api/documents/text`
Store pasted text as a document so it can be analysed, compared and reported on
like an uploaded file.

**Parameters:**
- `text` (required): The text to store (minimum 100 characters)
- `title` (optional): Document title
- `doc_type` (optional): `paper` (default) or `reference`

#### `POST /api/analysis/text`
Analyse pasted text in one call — similarity against the reference corpus plus
an AI-authorship estimate. Nothing is stored.

**Parameters:**
- `text` (required): The text to analyse (minimum 100 characters)

**Returns:** similarity scores, matched passages, source breakdown and the
AI-authorship result.

## Configuration

Edit `backend/config.py` to customize:

- `MAX_UPLOAD_SIZE`: Maximum file upload size (default: 10MB)
- `AI_DETECTION_THRESHOLD`: Threshold for AI detection (default: 0.7)
- `PLAGIARISM_THRESHOLD`: Threshold for plagiarism (default: 0.75)
- `MIN_TEXT_LENGTH`: Minimum text length (default: 50 characters)

## How It Works

### AI Detection Pipeline

1. **Text Preprocessing**: Split document into sentences
2. **Model Inference**: RoBERTa model analyzes each sentence
3. **Feature Extraction**:
   - Perplexity: Measures text predictability
   - Burstiness: Variation in sentence lengths
   - Entropy: Token randomness
4. **Scoring**: Combine metrics into overall AI probability
5. **Verdict**: Classify as Human, Mixed, or AI-Generated

### Plagiarism Detection Pipeline

1. **Document Indexing**: Build corpus of reference documents
2. **Similarity Analysis**:
   - TF-IDF vectorization and cosine similarity
   - Sentence-BERT semantic embeddings
   - Shingling with Jaccard similarity
3. **Source Matching**: Identify most similar documents
4. **Sentence Attribution**: Highlight plagiarized segments
5. **Reporting**: Generate detailed source citations

## Troubleshooting

### Common Issues

**Issue: Models not downloading**
- Check internet connection
- Ensure sufficient disk space (2GB+)
- Try manual download from HuggingFace

**Issue: Backend not starting**
- Verify Python version (3.9+)
- Check all dependencies installed: `pip list`
- Review error messages in console

**Issue: Frontend can't connect to backend**
- Ensure backend is running on port 8000
- Check CORS settings in `backend/main.py`
- Verify `http://localhost:8000/health` returns 200

**Issue: PDF generation fails**
- Install ReportLab: `pip install reportlab`
- Check write permissions in `reports/` directory

**Issue: Low accuracy**
- Add more documents to corpus for plagiarism detection
- Adjust thresholds in `backend/config.py`
- Use longer text samples (200+ words recommended)

## Performance

- **AI Detection**: ~2-5 seconds per document
- **Plagiarism Detection**: ~3-10 seconds per document
- **PDF Generation**: <1 second
- **Total Processing**: ~30-60 seconds for typical essay

**Optimization Tips:**
- Use GPU for faster inference (CUDA support)
- Batch process multiple documents
- Cache frequently checked documents

## Limitations

- **Model Accuracy**: Not 100% accurate, should be used as a tool, not absolute authority
- **Language**: Primarily English, limited multilingual support
- **Corpus Size**: Plagiarism detection improves with larger corpus
- **File Size**: Limited to 10MB per file
- **Processing Time**: Large documents take longer to process

## Academic Integrity Notice

This tool is designed to:
- **Assist** educators in detecting potential issues
- **Educate** students about academic integrity
- **Support** the review process with evidence

It should **NOT**:
- Replace human judgment
- Be the sole basis for academic decisions
- Be used without proper review and context

## Contributing

Contributions are welcome! Please:

1. Fork the repository
2. Create a feature branch
3. Make your changes
4. Add tests if applicable
5. Submit a pull request

## License

MIT License - See LICENSE file for details

## Support

For issues, questions, or contributions:
- GitHub Issues: [github.com/yourusername/openCheckAI/issues](https://github.com)
- Documentation: See `/docs` folder
- Email: support@opencheckAI.org

## Acknowledgments

- HuggingFace for transformer models
- Sentence-Transformers for semantic embeddings
- FastAPI for backend framework
- Next.js and Vercel for frontend framework
- ReportLab for PDF generation

## Citation

If you use OpenCheckAI in your research or institution, please cite:

```bibtex
@software{openCheckAI2025,
  title={OpenCheckAI: Open Source AI Content and Plagiarism Detection},
  author={Your Name},
  year={2025},
  url={https://github.com/yourusername/openCheckAI}
}
