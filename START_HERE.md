# 🚀 OpenCheckAI - Quick Start Guide

## One-Command Setup & Start

### Step 1: Automatic Setup (First Time Only)
```bash
npm run setup
```
This automatically:
- Creates and configures all environment variables
- Installs Python dependencies
- Installs Node.js dependencies
- Downloads AI detection models
- Sets up plagiarism reference corpus
- Creates required directories

### Step 2: Start Everything
```bash
npm run start:all
```
This automatically:
- Starts the backend API server (port 8000)
- Starts the frontend UI (port 3000)
- Configures environment variables if needed

### Step 3: Use the Application
Open your browser to: **http://localhost:3000**

Upload a document and both AI detection and plagiarism checking will run automatically!

---

## Manual Control (Optional)

If you prefer to start services separately:

### Start Backend Only
```bash
npm run start:backend
```

### Start Frontend Only
```bash
npm run dev
```

---

## Testing

### Test AI Detection
```bash
npm run test:ai
```

### Test Plagiarism Detection
```bash
npm run test:plagiarism
```

### Test Full Backend API
```bash
npm run test:backend
```

---

## How It Works

1. **Upload Document** - Drag & drop PDF, DOCX, or TXT files
2. **Automatic Analysis** - Both AI detection and plagiarism checking run simultaneously
3. **View Results** - See sentence-level highlighting with scores
4. **Download Report** - Get a comprehensive PDF report

---

## Environment Variables (Auto-Configured)

The setup script automatically creates `.env.local` with:
```
NEXT_PUBLIC_API_URL=http://localhost:8000
```

You don't need to configure anything manually!

---

## Troubleshooting

### Port Already in Use
If port 3000 or 8000 is busy:
```bash
# Kill processes on port 8000
lsof -ti:8000 | xargs kill -9

# Kill processes on port 3000
lsof -ti:3000 | xargs kill -9
```

### Models Not Downloaded
```bash
python scripts/download_models.py
```

### Corpus Not Setup
```bash
python scripts/setup_corpus.py
```

---

## Requirements

- **Python 3.8+** with pip
- **Node.js 18+** with npm
- **4GB RAM minimum** (for AI models)
- **2GB disk space** (for models and dependencies)

---

## Support

For issues or questions:
1. Check this guide first
2. Review the main README.md
3. Run the test scripts to verify setup
4. Check backend logs for errors

---

**That's it! Everything else is automatic. Just run `npm run setup` once, then `npm run start:all` anytime you want to use the system.**
