import re
from typing import Literal


DocType = Literal["lab_report", "prescription", "discharge_summary", "referral", "imaging_report", "medical_report", "insurance", "other"]


KEYWORDS = {
    "lab_report": [r"\bhemoglobin\b", r"\bwbc\b", r"\bplatelets\b", r"\bcbc\b", r"\bcreatinine\b", r"\bpotassium\b", r"reference range", r"result\s*:\s*"],
    "prescription": [r"\bRx\b", r"\bSig\b", r"Sig:\s*", r"\bdose\b", r"\bdosage\b", r"\brefill\b", r"\bdispense\b"],
    "discharge_summary": [r"discharge summary", r"hospital course", r"disposition", r"discharge diagnosis"],
    "referral": [r"\breferral\b", r"referred to", r"consultation"],
    "imaging_report": [r"\bCT\b", r"\bMRI\b", r"X[- ]?ray", r"ultrasound", r"findings:\s*", r"impression:\s*"],
    "insurance": [r"policy number", r"member id", r"claim number", r"authorization", r"coverage", r"payer", r"insurer", r"co[-\s]?pay", r"deductible"],
    "medical_report": [r"history of present illness", r"assessment and plan", r"past medical history", r"progress note", r"chief complaint"],
}


def detect_document_type(text: str) -> DocType:
    lowered = text.lower()
    for doc_type, patterns in KEYWORDS.items():
        for pat in patterns:
            if re.search(pat, lowered, re.IGNORECASE):
                return doc_type  # type: ignore[return-value]
    return "other"


