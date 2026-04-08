# Medicare HealthTech NLP Assistant (MVP)

FastAPI backend that ingests clinical documents (PDF/images), performs OCR and text extraction, generates dual-view summaries (patient-friendly, clinician-brief), and extracts basic medications and timelines.

## Setup

1. Python 3.10+
2. Install system dependency for OCR:
   - Windows: Install Tesseract OCR and add to PATH. Download from https://github.com/UB-Mannheim/tesseract/wiki
3. Create virtual env and install deps:

```bash
python -m venv .venv
. .venv/Scripts/activate
pip install -r requirements.txt
```

4. Environment

Copy `.env.example` to `.env` and adjust if needed.

## Run

```bash
uvicorn app.main:app --reload --port 8000
```

## API

- `GET /health` — health check
- `POST /ingest` — form-data file upload (pdf/png/jpg); returns extracted text
- `POST /summarize` — JSON body `{ text, audience: 'patient'|'clinician' }`
- `POST /process` — form-data: file or `text` + `redact_phi` + `max_sentences`; returns summaries, medications, timeline

## Notes

- OCR via pytesseract; install Tesseract engine separately.
- PDF text via pdfminer.six with PyPDF2 fallback.
- PHI redaction is a heuristic stub; replace with production-grade de-identification for HIPAA.


