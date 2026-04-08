from typing import Dict, Optional


def _split_sentences(text: str) -> list[str]:
    import re
    sentences = re.split(r"(?<=[.!?])\s+", text.strip())
    return [s.strip() for s in sentences if s.strip()]


def _lead_extract(sentences: list[str], max_sentences: int) -> str:
    return " ".join(sentences[:max_sentences])


def _abstractive_stub(text: str, max_sentences: int) -> str:
    sentences = _split_sentences(text)
    if not sentences:
        return ""
    if len(sentences) <= max_sentences:
        return " ".join(sentences)
    # naive abstraction: take first, middle, last
    first = sentences[0]
    middle = sentences[len(sentences)//2]
    last = sentences[-1]
    picks = [first, middle, last][:max_sentences]
    return " ".join(picks)


def _prefix_for_doc_type(doc_type: Optional[str]) -> Dict[str, str]:
    if doc_type == "lab_report":
        return {"patient": "Here is what your lab report means: ", "clinician": "Lab highlights: "}
    if doc_type == "imaging_report":
        return {"patient": "Imaging report explained simply: ", "clinician": "Imaging impression/findings: "}
    if doc_type == "prescription":
        return {"patient": "Your medication instructions in plain words: ", "clinician": "Prescription summary: "}
    if doc_type == "insurance":
        return {"patient": "Your insurance details in simple terms: ", "clinician": "Insurance details: "}
    if doc_type == "medical_report":
        return {"patient": "Medical note in everyday language: ", "clinician": "Clinical brief: "}
    return {"patient": "In simple terms: ", "clinician": "Key points: "}


def generate_dual_view_summary(text: str, max_sentences: int = 6, doc_type: Optional[str] = None) -> Dict[str, str]:
    sentences = _split_sentences(text)
    extractive = _lead_extract(sentences, max_sentences=max(2, max_sentences))
    abstractive = _abstractive_stub(text, max_sentences=max(2, max_sentences))

    prefixes = _prefix_for_doc_type(doc_type)
    patient = prefixes["patient"] + abstractive
    clinician = prefixes["clinician"] + extractive

    return {"patient": patient, "clinician": clinician}


def generate_ai_summary(text: str, max_sentences: int = 6, doc_type: Optional[str] = None) -> str:
    sentences = _split_sentences(text)
    if not sentences:
        return ""
    # Keep it simple and concise: 3-5 sentence single paragraph
    limit = max(3, min(max_sentences, 5))
    chosen = sentences[:limit]
    paragraph = " ".join(s.strip() for s in chosen)
    return paragraph


