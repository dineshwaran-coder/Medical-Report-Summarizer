from fastapi import FastAPI, Request, HTTPException, Depends, status, File, Form, UploadFile
from fastapi.responses import HTMLResponse, JSONResponse, FileResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel
from typing import List, Optional, Dict, Any
import os
import json
import uuid
from datetime import datetime, timedelta
import logging
from pathlib import Path

# Import database
from .database import summary_db
from .services.openai_analysis import ai_analyzer
from fastapi.security import OAuth2PasswordRequestForm

from app.services.ingest import extract_text_from_upload
from app.services.summarize import generate_dual_view_summary, generate_ai_summary
from app.services.extract import (
    extract_medications,
    extract_timeline,
    extract_lab_results,
    extract_imaging,
    extract_prescription,
    extract_insurance,
)
from app.services.advanced_analysis import generate_comprehensive_analysis
from app.services.fhir import parse_fhir
from app.utils.phi import redact_phi_in_text
from app.config import Settings, get_settings
from app.middleware.security import SecurityHeadersMiddleware
from app.utils.logging_config import configure_logging
from app.utils.doc_detect import detect_document_type
from app.services.reminders import store as reminder_store
from app.utils.translations import get_all_translations, get_translation
from app.auth import (
    authenticate_user,
    create_access_token,
    get_current_active_user,
    User,
    fake_users_db,
    ACCESS_TOKEN_EXPIRE_MINUTES,
)


class SummarizeRequest(BaseModel):
    text: str
    audience: str = "patient"
    max_sentences: int = 6


class ProcessResponse(BaseModel):
    summary: str
    medications: List[Dict[str, Any]]
    timeline: List[Dict[str, Any]]
    openai_enabled: bool = False


def create_app() -> FastAPI:
    app = FastAPI(title="Medicare HealthTech NLP Assistant", version="0.1.0")
    configure_logging()

    # Set up static files
    web_dir = Path(__file__).parent / "web"
    static_dir = web_dir / "static"
    static_dir.mkdir(exist_ok=True)  # Create static directory if it doesn't exist
    
    # Mount static files
    app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")
    
    # Set up templates
    templates = Jinja2Templates(directory=str(web_dir))

    # CORS (adjust for deployment)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/health")
    def health() -> Dict[str, str]:
        return {"status": "ok"}

    @app.get("/", response_class=HTMLResponse)
    async def root_ui(request: Request):
        return templates.TemplateResponse("index.html", {"request": request})

    # Auth pages
    @app.get("/login", response_class=HTMLResponse)
    async def login_page(request: Request):
        return templates.TemplateResponse("login.html", {"request": request})

    @app.get("/dashboard", response_class=HTMLResponse)
    async def dashboard_page(request: Request):
        # HTML page loads and validates token via JS
        return templates.TemplateResponse("dashboard.html", {"request": request})

    # Auth APIs
    @app.post("/token")
    async def login_for_access_token(form_data: OAuth2PasswordRequestForm = Depends()):
        user = authenticate_user(fake_users_db, form_data.username, form_data.password)
        if not user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Incorrect username or password",
                headers={"WWW-Authenticate": "Bearer"},
            )
        access_token_expires = timedelta(minutes=ACCESS_TOKEN_EXPIRE_MINUTES)
        access_token = create_access_token(
            data={"sub": user.username}, expires_delta=access_token_expires
        )
        return {"access_token": access_token, "token_type": "bearer"}

    @app.get("/users/me/", response_model=User)
    async def read_users_me(current_user: User = Depends(get_current_active_user)):
        return current_user

    @app.get("/scan")
    def scan_ui():
        index_path = Path(__file__).parent / "web" / "scan.html"
        return FileResponse(index_path)

    @app.get("/ai-analysis")
    def ai_analysis_ui():
        ai_path = Path(__file__).parent / "web" / "ai-analysis.html"
        return FileResponse(ai_path)

    @app.get("/document-processing")
    def document_processing_ui():
        doc_path = Path(__file__).parent / "web" / "document-processing.html"
        return FileResponse(doc_path)

    @app.get("/medication-extraction")
    def medication_extraction_ui():
        med_path = Path(__file__).parent / "web" / "medication-extraction.html"
        return FileResponse(med_path)

    @app.get("/lab-analysis")
    def lab_analysis_ui():
        lab_path = Path(__file__).parent / "web" / "lab-analysis.html"
        return FileResponse(lab_path)

    @app.get("/phi-protection")
    def phi_protection_ui():
        phi_path = Path(__file__).parent / "web" / "phi-protection.html"
        return FileResponse(phi_path)

    @app.get("/fhir-integration")
    def fhir_integration_ui():
        fhir_path = Path(__file__).parent / "web" / "fhir-integration.html"
        return FileResponse(fhir_path)

    @app.get("/test-multilingual")
    def test_multilingual_ui():
        test_path = Path(__file__).parent / "web" / "test-multilingual.html"
        return FileResponse(test_path)

    @app.post("/ingest")
    async def ingest(file: UploadFile = File(...), redact_phi: bool = Form(default=True)) -> Dict[str, Any]:
        try:
            text, meta = await extract_text_from_upload(file)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        if redact_phi:
            text = redact_phi_in_text(text)
        return {"text": text, "metadata": meta}

    @app.post("/summarize")
    async def summarize(payload: SummarizeRequest) -> Dict[str, str]:
        if not payload.text or not payload.text.strip():
            raise HTTPException(status_code=400, detail="Text is required")
        summaries = generate_dual_view_summary(payload.text, max_sentences=payload.max_sentences)
        if payload.audience == "patient":
            return {"summary": summaries["patient"]}
        elif payload.audience == "clinician":
            return {"summary": summaries["clinician"]}
        return summaries

    @app.post("/ingest/fhir")
    async def ingest_fhir(payload: Dict[str, Any], redact_phi: bool = True) -> Dict[str, Any]:
        try:
            text, meta = parse_fhir(payload)
        except ValueError as exc:
            raise HTTPException(status_code=400, detail=str(exc))
        if redact_phi:
            text = redact_phi_in_text(text)
        return {"text": text, "metadata": meta}

    @app.post("/process", response_model=ProcessResponse)
    async def process(
        file: Optional[UploadFile] = File(default=None),
        text: Optional[str] = Form(default=None),
        redact_phi: bool = Form(default=True),
        max_sentences: int = Form(default=6),
        doc_type_override: Optional[str] = Form(default=None),
        language: str = Form(default="en"),
    ) -> ProcessResponse:
        if not file and not text:
            raise HTTPException(status_code=400, detail="Provide either a file or text")

        if file:
            try:
                text_extracted, _ = await extract_text_from_upload(file)
            except ValueError as exc:
                raise HTTPException(status_code=400, detail=str(exc))
        else:
            text_extracted = text or ""

        if redact_phi:
            text_extracted = redact_phi_in_text(text_extracted)

        # Use comprehensive analysis service for detailed reporting with language support
        comprehensive_analysis = generate_comprehensive_analysis(
            text_extracted, 
            doc_type=doc_type_override, 
            max_sentences=int(max_sentences),
            language=language
        )
        
        # Add OpenAI status to response
        comprehensive_analysis["openai_enabled"] = ai_analyzer.is_enabled()
        
        return JSONResponse(comprehensive_analysis)

    # Reminders endpoints (in-memory demo)
    @app.get("/reminders")
    def list_reminders() -> List[Dict[str, str]]:
        return reminder_store.list()

    class CreateReminderRequest(BaseModel):
        title: str
        when: str  # ISO datetime

    @app.post("/reminders")
    def create_reminder(payload: CreateReminderRequest) -> Dict[str, str]:
        if not payload.title or not payload.when:
            raise HTTPException(status_code=400, detail="title and when are required")
        try:
            return reminder_store.create(payload.title, payload.when)
        except Exception as exc:
            raise HTTPException(status_code=400, detail=str(exc))

    @app.delete("/reminders/{rid}")
    def delete_reminder(rid: str) -> Dict[str, bool]:
        ok = reminder_store.delete(rid)
        if not ok:
            raise HTTPException(status_code=404, detail="Not found")
        return {"deleted": True}

    # Summary storage endpoints
    @app.get("/summaries")
    def list_summaries(limit: int = 50, offset: int = 0, search: Optional[str] = None) -> List[Dict[str, Any]]:
        """Get all stored summaries with optional search and pagination."""
        if search:
            return summary_db.search_summaries(search, limit=limit)
        return summary_db.list_summaries(limit=limit, offset=offset)

    class SummaryRequest(BaseModel):
        title: str
        content: str
        document_type: Optional[str] = None
        patient_info: Optional[Dict[str, str]] = None
        medications: Optional[List[Dict[str, Any]]] = None
        diagnoses: Optional[List[str]] = None
        created_at: Optional[str] = None

    @app.post("/summaries")
    def create_summary(payload: SummaryRequest) -> Dict[str, str]:
        """Store a new summary in the database."""
        if not payload.title or not payload.content:
            raise HTTPException(status_code=400, detail="title and content are required")
        
        try:
            summary_id = summary_db.create_summary(
                title=payload.title,
                content=payload.content,
                document_type=payload.document_type or "medical_report",
                patient_info=payload.patient_info,
                medications=payload.medications,
                diagnoses=payload.diagnoses
            )
            
            return {"id": summary_id, "message": "Summary saved successfully to database"}
        except Exception as e:
            raise HTTPException(status_code=500, detail=f"Failed to save summary: {str(e)}")

    @app.get("/summaries/{summary_id}")
    def get_summary(summary_id: str) -> Dict[str, Any]:
        """Get a specific summary by ID with full details."""
        summary = summary_db.get_summary(summary_id)
        if not summary:
            raise HTTPException(status_code=404, detail="Summary not found")
        return summary

    @app.put("/summaries/{summary_id}")
    def update_summary(summary_id: str, payload: SummaryRequest) -> Dict[str, str]:
        """Update an existing summary."""
        success = summary_db.update_summary(summary_id, payload.title, payload.content)
        if not success:
            raise HTTPException(status_code=404, detail="Summary not found")
        return {"message": "Summary updated successfully"}

    @app.delete("/summaries/{summary_id}")
    def delete_summary(summary_id: str) -> Dict[str, bool]:
        """Delete a summary by ID."""
        success = summary_db.delete_summary(summary_id)
        if not success:
            raise HTTPException(status_code=404, detail="Summary not found")
        return {"deleted": True}

    @app.get("/summaries/statistics")
    def get_summary_statistics() -> Dict[str, Any]:
        """Get database statistics."""
        return summary_db.get_statistics()

    @app.get("/summaries/export")
    def export_summaries(format: str = "json") -> str:
        """Export all summaries in specified format."""
        try:
            return summary_db.export_summaries(format)
        except ValueError as e:
            raise HTTPException(status_code=400, detail=str(e))

    # Language support endpoints
    @app.get("/translations/{language}")
    def get_translations(language: str) -> Dict[str, str]:
        """Get all translations for a specific language."""
        if language not in ["en", "ta"]:
            raise HTTPException(status_code=400, detail="Supported languages: en, ta")
        return get_all_translations(language)
    
    @app.get("/languages")
    def get_supported_languages() -> Dict[str, List[Dict[str, str]]]:
        """Get list of supported languages."""
        return {
            "languages": [
                {"code": "en", "name": "English", "native": "English"},
                {"code": "ta", "name": "Tamil", "native": "தமிழ்"}
            ]
        }

    return app


app = create_app()

if __name__ == "__main__":
    import uvicorn
    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)


