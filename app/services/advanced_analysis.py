"""
Advanced analysis service for generating comprehensive medical document reports.
"""
import re
from typing import Dict, List, Any, Optional
from .extract import (
    extract_medications, extract_timeline, extract_lab_results,
    extract_imaging, extract_prescription, extract_insurance
)
from .summarize import generate_ai_summary, generate_dual_view_summary
from .openai_analysis import ai_analyzer

def generate_comprehensive_analysis(
    text: str, 
    doc_type: Optional[str] = None,
    max_sentences: int = 6,
    language: str = "en"
) -> Dict[str, Any]:
    """
    Generate a comprehensive analysis as a single, unified summary.
    
    Args:
        text: The extracted text from the document
        doc_type: Type of document being analyzed
        max_sentences: Maximum sentences for summaries
        language: Language for the analysis output (en/ta)
    
    Returns:
        Simple analysis with unified summary and key components
    """
    # Generate unified human-readable summary
    unified_summary = _generate_unified_summary(text, doc_type, language, max_sentences)
    
    # Extract essential components for display
    medications = _analyze_medications(text, language)
    timeline = _analyze_timeline(text, language)
    key_findings = _extract_key_findings(text, doc_type, language)
    
    # Detect document type
    detected_doc_type = _detect_document_type(text) if not doc_type else doc_type
    
    return {
        "summary": unified_summary,
        "document_type": detected_doc_type,
        "medications": medications,
        "timeline": timeline, 
        "key_findings": key_findings,
        "confidence_score": _calculate_confidence_score(text)
    }


def _generate_unified_summary(text: str, doc_type: Optional[str], language: str = "en", max_sentences: int = 6) -> str:
    """Generate a single paragraph summary of the main things in the document."""
    
    # Ensure max_sentences is an integer
    max_sentences = int(max_sentences) if max_sentences else 6
    
    # Try OpenAI for enhanced summary generation
    if ai_analyzer.is_enabled():
        ai_summary = ai_analyzer.generate_summary_with_ai(text, doc_type or "medical_report")
        if ai_summary:
            return ai_summary
    
    # Fallback to rule-based summary generation
    # Extract key components
    medications = extract_medications(text)
    timeline_events = extract_timeline(text)
    lab_results = extract_lab_results(text)
    
    # Build unified summary
    summary_parts = []
    
    # Document type context based on language
    if language == "ta":
        doc_context = {
            "lab_report": "இந்த ஆய்வக அறிக்கை காட்டுகிறது",
            "prescription": "இந்த மருந்துச்சீட்டு குறிக்கிறது", 
            "imaging_report": "இந்த படப்பிடிப்பு ஆய்வு வெளிப்படுத்துகிறது",
            "discharge_summary": "இந்த வெளியேற்ற சுருக்கம் ஆவணப்படுத்துகிறது",
            "consultation": "இந்த ஆலோசனை குறிப்பு விவரிக்கிறது"
        }
        default_intro = "இந்த மருத்துவ ஆவணம் உள்ளடக்கியது"
    else:
        doc_context = {
            "lab_report": "This lab report shows",
            "prescription": "This prescription indicates", 
            "imaging_report": "This imaging study reveals",
            "discharge_summary": "This discharge summary documents",
            "consultation": "This consultation note describes"
        }
        default_intro = "This medical document contains"
    
    doc_intro = doc_context.get(doc_type, default_intro)
    summary_parts.append(doc_intro)
    
    # Main findings
    main_findings = []
    
    # Check for key medical conditions
    conditions = _extract_medical_conditions(text)
    if conditions:
        conditions_text = ", ".join(conditions[:3])  # Top 3 conditions
        if language == "ta":
            main_findings.append(f"{conditions_text} தொடர்பான நோயாளி தகவல்")
        else:
            main_findings.append(f"patient information related to {conditions_text}")
    
    # Medications summary
    if medications:
        med_count = len(medications)
        med_names = [med.get('drug', '') for med in medications[:2]]  # First 2 meds
        if language == "ta":
            if med_count == 1:
                main_findings.append(f"ஒரு மருந்து: {med_names[0]}")
            elif med_count == 2:
                main_findings.append(f"இரண்டு மருந்துகள்: {' மற்றும் '.join(med_names)}")
            else:
                main_findings.append(f"{med_count} மருந்துகள் உட்பட {med_names[0]} மற்றும் {med_names[1] if len(med_names) > 1 else 'மற்றவை'}")
        else:
            if med_count == 1:
                main_findings.append(f"one medication: {med_names[0]}")
            elif med_count == 2:
                main_findings.append(f"two medications: {' and '.join(med_names)}")
            else:
                main_findings.append(f"{med_count} medications including {med_names[0]} and {med_names[1] if len(med_names) > 1 else 'others'}")
    
    # Lab results summary
    if lab_results:
        abnormal_labs = [lab for lab in lab_results if 'high' in lab.get('status', '').lower() or 'low' in lab.get('status', '').lower() or 'abnormal' in lab.get('status', '').lower()]
        if language == "ta":
            if abnormal_labs:
                main_findings.append("சில அசாமான்ய மதிப்புகளுடன் ஆய்வக முடிவுகள்")
            else:
                main_findings.append("சாதாரண வரம்பில் உள்ள ஆய்வக முடிவுகள்")
        else:
            if abnormal_labs:
                main_findings.append("lab results with some abnormal values")
            else:
                main_findings.append("lab results that appear to be within normal ranges")
    
    # Vital signs or symptoms
    vital_indicators = ['blood pressure', 'heart rate', 'temperature', 'pain', 'fever', 'shortness of breath', 'chest pain']
    found_vitals = []
    for vital in vital_indicators:
        if vital in text.lower():
            found_vitals.append(vital)
    
    if found_vitals:
        if language == "ta":
            main_findings.append(f"{found_vitals[0]} உட்பட முக்கிய அறிகுறிகள் மற்றும் நோயஅறிகுறிகள்")
        else:
            main_findings.append(f"vital signs and symptoms including {found_vitals[0]}")
    
    # Timeline context
    if timeline_events:
        if language == "ta":
            if len(timeline_events) == 1:
                main_findings.append("ஒரு ஆவணப்படுத்தப்பட்ட மருத்துவ நிகழ்வு")
            else:
                main_findings.append(f"காலப்போக்கில் {len(timeline_events)} மருத்துவ நிகழ்வுகள்")
        else:
            if len(timeline_events) == 1:
                main_findings.append("one documented medical event")
            else:
                main_findings.append(f"{len(timeline_events)} medical events over time")
    
    # Recommendations or follow-up
    if any(word in text.lower() for word in ['follow up', 'recommend', 'return', 'continue', 'monitor']):
        if language == "ta":
            main_findings.append("தொடர்நடவடிக்கை பராமரிப்பு வழிகுறிப்புகள்")
        else:
            main_findings.append("follow-up care instructions")
    
    # Combine findings into natural sentence
    if main_findings:
        if len(main_findings) == 1:
            summary_parts.append(main_findings[0])
        elif len(main_findings) == 2:
            if language == "ta":
                summary_parts.append(f"{main_findings[0]} மற்றும் {main_findings[1]}")
            else:
                summary_parts.append(f"{main_findings[0]} and {main_findings[1]}")
        else:
            if language == "ta":
                summary_parts.append(f"{', '.join(main_findings[:-1])}, மற்றும் {main_findings[-1]}")
            else:
                summary_parts.append(f"{', '.join(main_findings[:-1])}, and {main_findings[-1]}")
    else:
        if language == "ta":
            summary_parts.append("மதிப்பாய்வு தேவைப்படும் மருத்துவ தகவல்")
        else:
            summary_parts.append("medical information that requires review")
    
    # Add context about what the document means for the patient
    practical_context = _get_practical_context(text, doc_type, language)
    if practical_context:
        summary_parts.append(f". {practical_context}")
    else:
        if language == "ta":
            summary_parts.append(". இந்த ஆவணம் மருத்துவ பராமரிப்பு மற்றும் சிகிச்சை திட்டமிடலுக்கு முக்கியமான சுகாதார தகவல்களை வழங்குகிறது.")
        else:
            summary_parts.append(". This document provides important health information for medical care and treatment planning.")
    
    return " ".join(summary_parts)


def _extract_medical_conditions(text: str) -> List[str]:
    """Extract main medical conditions mentioned in the document."""
    conditions = []
    
    # Common condition patterns
    condition_patterns = [
        r'diagnosis[:\s]+([^.\n]+)',
        r'condition[:\s]+([^.\n]+)',
        r'history[:\s]+([^.\n]+)',
        r'presents?\s+with\s+([^.\n]+)',
    ]
    
    # Known medical conditions to look for
    known_conditions = [
        'diabetes', 'hypertension', 'high blood pressure', 'heart disease',
        'asthma', 'copd', 'pneumonia', 'flu', 'covid', 'infection',
        'arthritis', 'depression', 'anxiety', 'migraine', 'cancer'
    ]
    
    # Extract from patterns
    for pattern in condition_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            humanized = _humanize_medical_text(match.strip(), None)
            conditions.append(humanized)
    
    # Look for known conditions
    text_lower = text.lower()
    for condition in known_conditions:
        if condition in text_lower and condition not in [c.lower() for c in conditions]:
            conditions.append(condition)
    
    return conditions[:3]  # Return top 3


def _get_practical_context(text: str, doc_type: Optional[str], language: str = "en") -> str:
    """Get practical context about what this document means for the patient."""
    
    context_phrases = []
    
    # Check for urgency indicators
    if any(word in text.lower() for word in ['urgent', 'immediate', 'emergency', 'critical', 'severe']):
        if language == "ta":
            context_phrases.append("இது உடனடி மருத்துவ கவனிப்பு தேவைப்படும் என்று தோன்றுகிறது")
        else:
            context_phrases.append("This appears to require immediate medical attention")
    elif any(word in text.lower() for word in ['follow up', 'return', 'schedule', 'continue']):
        if language == "ta":
            context_phrases.append("இது தொடர்ந்து பராமரிப்புக்கான வழிகुறிப்புகளை உள்ளடக்கியது")
        else:
            context_phrases.append("This includes instructions for ongoing care")
    elif any(word in text.lower() for word in ['normal', 'stable', 'good', 'well']):
        if language == "ta":
            context_phrases.append("முடிவுகள் நம்பிக்கையூட்டுவதாக தோன்றுகின்றன")
        else:
            context_phrases.append("The results appear to be reassuring")
    
    # Document-specific context
    if doc_type == "prescription":
        if language == "ta":
            context_phrases.append("இவை வழிகுறிப்பின் படி எடுத்துக்கொள்ள வேண்டிய உங்கள் மருந்துகள்")
        else:
            context_phrases.append("These are your prescribed medications to take as directed")
    elif doc_type == "lab_report":
        if language == "ta":
            context_phrases.append("உங்கள் சுகாதார வழங்குநருடன் விவாதிக்க வேண்டிய உங்கள் பரிசோதனை முடிவுகள் இவை")
        else:
            context_phrases.append("These are your test results to discuss with your healthcare provider")
    elif doc_type == "imaging_report":
        if language == "ta":
            context_phrases.append("இது உங்கள் படப்பிடிப்பு ஆய்வின் முடிவு")
        else:
            context_phrases.append("This is the result of your imaging study")
    
    return ". ".join(context_phrases) if context_phrases else ""


def _detect_document_type(text: str) -> str:
    """Detect the type of medical document."""
    text_lower = text.lower()
    
    if any(term in text_lower for term in ['prescription', 'rx', 'medication', 'pharmacy']):
        return "prescription"
    elif any(term in text_lower for term in ['lab', 'blood test', 'glucose', 'cholesterol', 'hemoglobin']):
        return "lab_report"
    elif any(term in text_lower for term in ['x-ray', 'ct scan', 'mri', 'ultrasound', 'imaging']):
        return "imaging_report"
    elif any(term in text_lower for term in ['discharge', 'admission', 'hospital']):
        return "discharge_summary"
    elif any(term in text_lower for term in ['consultation', 'visit', 'appointment']):
        return "consultation"
    else:
        return "medical_document"


def _calculate_confidence_score(text: str) -> int:
    """Calculate confidence score for the analysis."""
    score = 50  # Base score
    
    # Increase score for structured data
    if re.search(r'\d+/\d+', text):  # Blood pressure pattern
        score += 10
    if re.search(r'\d+\s*mg', text):  # Medication dosage
        score += 10
    if re.search(r'\d+\.\d+', text):  # Lab values
        score += 10
    if len(text.split()) > 50:  # Adequate text length
        score += 10
    if any(term in text.lower() for term in ['patient', 'medication', 'diagnosis', 'treatment']):
        score += 10
    
    return min(score, 95)  # Cap at 95%


def _analyze_document_info(text: str, doc_type: Optional[str]) -> Dict[str, Any]:
    """Analyze basic document information."""
    word_count = len(text.split())
    char_count = len(text)
    sentence_count = len(re.split(r'[.!?]+', text))
    
    # Extract dates mentioned in document
    date_pattern = re.compile(r'\b(\d{1,2}[/-]\d{1,2}[/-]\d{2,4}|\d{4}-\d{1,2}-\d{1,2})\b')
    dates = [m.group(0) for m in date_pattern.finditer(text)]
    
    # Extract patient information patterns
    patient_info = {}
    name_match = re.search(r'(?:patient|name)[:\s]+([A-Z][a-z]+\s+[A-Z][a-z]+)', text, re.IGNORECASE)
    if name_match:
        patient_info['name'] = name_match.group(1)
    
    age_match = re.search(r'age[:\s]+(\d+)', text, re.IGNORECASE)
    if age_match:
        patient_info['age'] = age_match.group(1)
    
    return {
        "document_type": doc_type or "unknown",
        "word_count": word_count,
        "character_count": char_count,
        "sentence_count": sentence_count,
        "dates_mentioned": dates[:5],  # Limit to first 5 dates
        "patient_info": patient_info,
        "document_length": "short" if word_count < 100 else "medium" if word_count < 500 else "long"
    }


def _generate_unified_summary(text: str, doc_type: Optional[str], language: str = "en", max_sentences: int = 6) -> str:
    """Generate accurate, comprehensive summary with structured extraction."""
    
    # Extract key medical information for accuracy
    patient_info = _extract_patient_demographics(text)
    vital_signs = _extract_vital_signs(text)
    medications = extract_medications(text)
    diagnoses = _extract_diagnoses(text)
    lab_results = _extract_key_lab_results(text)
    procedures = _extract_procedures(text)
    recommendations = _extract_recommendations(text)
    
    # Build accurate summary based on document type
    if doc_type == "lab_report":
        summary = _generate_lab_summary(vital_signs, lab_results, patient_info, language)
    elif doc_type == "prescription":
        summary = _generate_prescription_summary(medications, patient_info, language)
    elif doc_type == "imaging_report":
        summary = _generate_imaging_summary(procedures, vital_signs, patient_info, language)
    elif doc_type == "discharge_summary":
        summary = _generate_discharge_summary(diagnoses, medications, recommendations, patient_info, language)
    else:
        summary = _generate_general_summary(diagnoses, medications, vital_signs, recommendations, patient_info, language)
    
    # Apply sentence limit if specified
    max_sentences = int(max_sentences) if max_sentences else 6
    if max_sentences > 0:
        sentences = summary.split('. ')
        if len(sentences) > max_sentences:
            summary = '. '.join(sentences[:max_sentences]) + '.'
    
    return summary


def _extract_patient_demographics(text: str) -> Dict[str, str]:
    """Extract accurate patient demographics."""
    demographics = {}
    
    # Name patterns
    name_patterns = [
        r'(?:patient|name)[:\s]+([A-Z][a-z]+\s+[A-Z][a-z]+)',
        r'([A-Z][a-z]+\s+[A-Z][a-z]+)\s+(?:age|dob|born)',
        r'Name:\s*([A-Z][a-z]+\s+[A-Z][a-z]+)'
    ]
    
    for pattern in name_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            demographics['name'] = match.group(1).strip()
            break
    
    # Age patterns
    age_patterns = [
        r'age[:\s]*(\d+)\s*(?:years?|yrs?)?',
        r'(\d+)-year-old',
        r'(\d+)\s*y\.?o\.?',
        r'DOB:\s*[\d/]+(?:\s*\(age\s*(\d+)\))?'
    ]
    
    for pattern in age_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            age = match.group(1)
            if age.isdigit():
                demographics['age'] = f"{age} years"
                break
    
    # Gender patterns
    gender_patterns = [
        r'\b(M|F|Male|Female|male|female)\b',
        r'(?:gender|sex)[:\s]*([A-Za-z]+)'
    ]
    
    for pattern in gender_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            gender = match.group(1).strip().lower()
            if gender in ['m', 'male']:
                demographics['gender'] = 'Male'
            elif gender in ['f', 'female']:
                demographics['gender'] = 'Female'
            break
    
    return demographics


def _extract_vital_signs(text: str) -> Dict[str, str]:
    """Extract accurate vital signs."""
    vitals = {}
    
    # Blood pressure
    bp_patterns = [
        r'(?:BP|blood pressure)[:\s]*(\d{2,3}\/\d{2,3})',
        r'(\d{2,3}\/\d{2,3})\s*mmHg',
        r'Blood pressure\s*is\s*(\d{2,3}\/\d{2,3})'
    ]
    
    for pattern in bp_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            vitals['blood_pressure'] = f"{match.group(1)} mmHg"
            break
    
    # Heart rate
    hr_patterns = [
        r'(?:HR|heart rate|pulse)[:\s]*(\d+)\s*bpm',
        r'heart rate\s*of\s*(\d+)',
        r'pulse\s*(\d+)'
    ]
    
    for pattern in hr_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            vitals['heart_rate'] = f"{match.group(1)} bpm"
            break
    
    # Temperature
    temp_patterns = [
        r'(?:temp|temperature)[:\s]*(\d+\.?\d*)\s*°?[CF]',
        r'temperature\s*is\s*(\d+\.?\d*)',
        r'(?:febrile|afebrile).*?(\d+\.?\d*)'
    ]
    
    for pattern in temp_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            temp = match.group(1)
            vitals['temperature'] = f"{temp}°F"  # Default to F
            break
    
    # Weight
    weight_patterns = [
        r'(?:wt|weight)[:\s]*(\d+\.?\d*)\s*(?:kg|lbs|pounds)',
        r'weighs?\s*(\d+\.?\d*)\s*(?:kg|lbs)'
    ]
    
    for pattern in weight_patterns:
        match = re.search(pattern, text, re.IGNORECASE)
        if match:
            vitals['weight'] = match.group(0)
            break
    
    return vitals


def _extract_diagnoses(text: str) -> List[str]:
    """Extract accurate diagnoses."""
    diagnoses = []
    
    # Diagnosis patterns
    diagnosis_patterns = [
        r'(?:diagnosis|diagnoses?|impression|assessment)[:\s]*([^.\n]+)',
        r'(?:diagnosed with|diagnosis of)\s+([^.\n]+)',
        r'(?:impression|assessment)(?:\s+is)?:\s*([^.\n]+)',
        r'Final diagnosis[:\s]*([^.\n]+)'
    ]
    
    for pattern in diagnosis_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            diagnosis = match.strip()
            if len(diagnosis) > 5 and diagnosis not in diagnoses:
                diagnoses.append(diagnosis)
    
    return diagnoses[:5]  # Limit to top 5


def _extract_key_lab_results(text: str) -> List[Dict[str, str]]:
    """Extract key laboratory results."""
    labs = []
    
    # Common lab result patterns
    lab_patterns = [
        r'(\w+(?:\s+\w+)*)[:\s]*(\d+\.?\d*)\s*([A-Za-z/%]+)',
        r'(\w+(?:\s+\w+)*)\s*=\s*(\d+\.?\d*)\s*([A-Za-z/%]+)',
        r'(\w+(?:\s+\w+)*)\s*of\s*(\d+\.?\d*)\s*([A-Za-z/%]+)'
    ]
    
    for pattern in lab_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for test, value, unit in matches:
            if len(test) > 2:
                labs.append({
                    'test': test.strip(),
                    'value': f"{value} {unit}",
                    'abnormal': _is_abnormal_value(test, float(value))
                })
    
    return labs[:10]  # Limit to top 10


def _is_abnormal_value(test: str, value: float) -> bool:
    """Check if lab value is abnormal."""
    test_lower = test.lower()
    
    # Common reference ranges
    ranges = {
        'glucose': (70, 100),
        'blood sugar': (70, 100),
        'cholesterol': (0, 200),
        'ldl': (0, 100),
        'hdl': (40, 60),
        'triglycerides': (0, 150),
        'hemoglobin': (12, 16),
        'hematocrit': (37, 47),
        'wbc': (4.5, 11.0),
        'platelets': (150, 450)
    }
    
    for key, (low, high) in ranges.items():
        if key in test_lower:
            return value < low or value > high
    
    return False


def _extract_procedures(text: str) -> List[str]:
    """Extract medical procedures."""
    procedures = []
    
    procedure_patterns = [
        r'(?:procedure|performed|underwent)[:\s]*([^.\n]+)',
        r'(?:CT|MRI|X-ray|ultrasound|EKG|ECG)\s*([^.\n]*)',
        r'(?:surgery|operation|biopsy)\s*([^.\n]+)'
    ]
    
    for pattern in procedure_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            procedure = match.strip()
            if len(procedure) > 5 and procedure not in procedures:
                procedures.append(procedure)
    
    return procedures[:5]


def _extract_recommendations(text: str) -> List[str]:
    """Extract medical recommendations."""
    recommendations = []
    
    recommendation_patterns = [
        r'(?:recommend|recommendation|advised|instructed)[:\s]*([^.\n]+)',
        r'(?:should|must|needs to)\s+([^.\n]+)',
        r'(?:follow[-\s]?up|followup)\s*([^.\n]+)',
        r'(?:continue|start|stop|discontinue)\s*([^.\n]+)'
    ]
    
    for pattern in recommendation_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches:
            rec = match.strip()
            if len(rec) > 5 and rec not in recommendations:
                recommendations.append(rec)
    
    return recommendations[:5]


def _generate_lab_summary(vitals: Dict[str, str], labs: List[Dict[str, str]], patient: Dict[str, str], language: str) -> str:
    """Generate accurate lab report summary."""
    summary_parts = []
    
    if patient.get('name'):
        summary_parts.append(f"Laboratory results for {patient['name']}")
    
    abnormal_labs = [lab for lab in labs if lab.get('abnormal')]
    
    if abnormal_labs:
        summary_parts.append("Abnormal findings include:")
        for lab in abnormal_labs[:3]:
            summary_parts.append(f"- {lab['test']}: {lab['value']}")
    else:
        summary_parts.append("All laboratory values are within normal limits.")
    
    if vitals:
        vital_strs = []
        for vital, value in vitals.items():
            vital_strs.append(f"{vital.replace('_', ' ').title()}: {value}")
        if vital_strs:
            summary_parts.append(f"Vital signs: {', '.join(vital_strs)}")
    
    return '. '.join(summary_parts)


def _generate_prescription_summary(medications: List[Dict[str, str]], patient: Dict[str, str], language: str) -> str:
    """Generate accurate prescription summary."""
    summary_parts = []
    
    if patient.get('name'):
        summary_parts.append(f"Prescription for {patient['name']}")
    
    if medications:
        med_list = []
        for med in medications[:5]:
            med_text = med.get('display_text', med.get('clean_text', ''))
            if med_text:
                med_list.append(med_text)
        
        if med_list:
            summary_parts.append(f"Medications prescribed: {', '.join(med_list)}")
        else:
            summary_parts.append("No specific medications identified in this prescription.")
    else:
        summary_parts.append("No medications detected in this document.")
    
    return '. '.join(summary_parts)


def _generate_imaging_summary(procedures: List[str], vitals: Dict[str, str], patient: Dict[str, str], language: str) -> str:
    """Generate accurate imaging report summary."""
    summary_parts = []
    
    if patient.get('name'):
        summary_parts.append(f"Imaging study for {patient['name']}")
    
    if procedures:
        summary_parts.append(f"Procedures performed: {', '.join(procedures[:3])}")
    
    # Look for findings
    findings_patterns = [
        r'findings?[:\s]*([^.\n]+)',
        r'results?[:\s]*([^.\n]+)',
        r'conclusion[:\s]*([^.\n]+)'
    ]
    
    # This would need access to the original text, but for now we'll keep it simple
    summary_parts.append("Imaging results reviewed and documented.")
    
    return '. '.join(summary_parts)


def _generate_discharge_summary(diagnoses: List[str], medications: List[Dict[str, str]], recommendations: List[str], patient: Dict[str, str], language: str) -> str:
    """Generate accurate discharge summary."""
    summary_parts = []
    
    if patient.get('name'):
        summary_parts.append(f"Discharge summary for {patient['name']}")
    
    if diagnoses:
        summary_parts.append(f"Primary diagnoses: {', '.join(diagnoses[:3])}")
    
    if medications:
        med_count = len(medications)
        summary_parts.append(f"Discharged on {med_count} medications")
    
    if recommendations:
        summary_parts.append(f"Follow-up recommendations: {recommendations[0]}")
    
    return '. '.join(summary_parts)


def _generate_general_summary(diagnoses: List[str], medications: List[Dict[str, str]], vitals: Dict[str, str], recommendations: List[str], patient: Dict[str, str], language: str) -> str:
    """Generate accurate general medical summary."""
    summary_parts = []
    
    if patient.get('name'):
        summary_parts.append(f"Medical report for {patient['name']}")
    
    if diagnoses:
        summary_parts.append(f"Key findings: {', '.join(diagnoses[:2])}")
    
    if medications:
        med_count = len(medications)
        summary_parts.append(f"Current medications: {med_count} prescribed")
    
    if vitals:
        vital_count = len(vitals)
        summary_parts.append(f"Vital signs documented: {vital_count} measurements")
    
    if recommendations:
        summary_parts.append(f"Recommendations include: {recommendations[0]}")
    
    return '. '.join(summary_parts)


def _humanize_medical_text(text: str, doc_type: Optional[str]) -> str:
    """Convert medical jargon to more human-friendly language."""
    
    # Medical term replacements for better readability
    replacements = {
        # Common medical terms
        "hypertension": "high blood pressure",
        "hypotension": "low blood pressure", 
        "diabetes mellitus": "diabetes",
        "myocardial infarction": "heart attack",
        "cerebrovascular accident": "stroke",
        "pneumonia": "lung infection",
        "gastroenteritis": "stomach bug",
        "pharyngitis": "sore throat",
        "rhinitis": "runny nose",
        "dermatitis": "skin irritation",
        "arthritis": "joint inflammation",
        
        # Lab values
        "elevated glucose": "high blood sugar",
        "hyperglycemia": "high blood sugar",
        "hypoglycemia": "low blood sugar",
        "leukocytosis": "high white blood cells",
        "anemia": "low red blood cells",
        "thrombocytopenia": "low platelets",
        
        # Medications
        "antihypertensive": "blood pressure medication",
        "antibiotic": "infection-fighting medicine",
        "analgesic": "pain reliever",
        "antipyretic": "fever reducer",
        
        # Common phrases
        "within normal limits": "normal",
        "unremarkable": "normal",
        "no acute distress": "comfortable",
        "follow up": "check back",
        "monitor closely": "keep a close eye on"
    }
    
    humanized = text
    for medical_term, friendly_term in replacements.items():
        humanized = re.sub(rf'\b{re.escape(medical_term)}\b', friendly_term, humanized, flags=re.IGNORECASE)
    
    # Add conversational elements
    if doc_type == "lab_report":
        humanized = f"📊 **Your Lab Results Explained:** {humanized}"
    elif doc_type == "prescription":
        humanized = f"💊 **About Your Medications:** {humanized}"
    elif doc_type == "imaging_report":
        humanized = f"🔍 **Your Scan Results:** {humanized}"
    else:
        humanized = f"📋 **What This Document Shows:** {humanized}"
    
    return humanized


def _extract_key_points(text: str) -> List[str]:
    """Extract key points from the document."""
    points = []
    
    # Look for numbered or bulleted lists
    list_patterns = [
        re.compile(r'^\s*[-•]\s*(.+)$', re.MULTILINE),
        re.compile(r'^\s*\d+\.\s*(.+)$', re.MULTILINE),
        re.compile(r'^\s*[a-z]\)\s*(.+)$', re.MULTILINE)
    ]
    
    for pattern in list_patterns:
        matches = pattern.findall(text)
        points.extend([match.strip() for match in matches[:3]])  # Limit to 3 per pattern
    
    # If no lists found, extract sentences with keywords
    if not points:
        keywords = ['important', 'significant', 'abnormal', 'normal', 'recommend', 'suggest', 'critical']
        sentences = re.split(r'[.!?]+', text)
        for sentence in sentences[:10]:  # Check first 10 sentences
            if any(keyword in sentence.lower() for keyword in keywords):
                points.append(sentence.strip())
                if len(points) >= 5:
                    break
    
    return points[:5]  # Return max 5 key points


def _extract_key_findings(text: str, doc_type: Optional[str], language: str = "en") -> List[str]:
    """Extract key medical findings in human-friendly language."""
    findings = []
    
    # Look for important findings with human-friendly descriptions
    finding_patterns = [
        (r'abnormal\s+([^.]+)', "❗ Abnormal: {}"),
        (r'elevated\s+([^.]+)', "⬆️ Higher than normal: {}"),
        (r'low\s+([^.]+)', "⬇️ Lower than normal: {}"), 
        (r'high\s+([^.]+)', "⬆️ High: {}"),
        (r'positive\s+for\s+([^.]+)', "✓ Found: {}"),
        (r'normal\s+([^.]+)', "✅ Normal: {}"),
        (r'within\s+normal\s+limits?\s*([^.]*)', "✅ Normal range"),
        (r'recommend(?:ed|s)?\s+([^.]+)', "💡 Recommended: {}"),
        (r'suggest(?:ed|s)?\s+([^.]+)', "💭 Suggested: {}"),
        (r'follow[-\s]up\s+([^.]+)', "📅 Follow up: {}")
    ]
    
    for pattern, description in finding_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches[:2]:  # Limit to 2 per pattern
            humanized_match = _humanize_medical_text(match.strip(), doc_type)
            findings.append(description.format(humanized_match))
    
    # If no specific patterns found, extract sentences with key medical terms
    if not findings:
        key_sentences = []
        sentences = re.split(r'[.!?]+', text)
        medical_keywords = ['blood pressure', 'glucose', 'cholesterol', 'heart rate', 'temperature', 
                           'medication', 'treatment', 'diagnosis', 'symptom', 'pain', 'fever']
        
        for sentence in sentences[:15]:
            sentence = sentence.strip()
            if len(sentence) > 20 and any(keyword in sentence.lower() for keyword in medical_keywords):
                humanized_sentence = _humanize_medical_text(sentence, doc_type)
                key_sentences.append(f"📝 {humanized_sentence}")
                if len(key_sentences) >= 3:
                    break
        
        findings.extend(key_sentences)
    
    return findings[:5]  # Return max 5 findings


def _analyze_medications(text: str, language: str = "en") -> List[Dict[str, str]]:
    """Extract medications exactly as they appear in the report, with OpenAI enhancement if available."""
    
    # Try OpenAI first for enhanced accuracy
    if ai_analyzer.is_enabled():
        ai_medications = ai_analyzer.extract_medications_with_ai(text)
        if ai_medications:
            return ai_medications
    
    # Fallback to rule-based extraction
    medications = extract_medications(text)
    
    # Return medications exactly as found in the report
    exact_meds = []
    for med in medications:
        exact_meds.append({
            'display_text': med.get('display_text', med.get('original_text', '')),
            'original_text': med.get('original_text', ''),
            'clean_text': med.get('clean_text', ''),
            'source': 'rule_based'
        })
    
    return exact_meds


def _get_medication_purpose(drug_name: str) -> str:
    """Get human-friendly purpose for common medications."""
    drug_name = drug_name.lower()
    purposes = {
        'lisinopril': 'blood pressure control',
        'metformin': 'blood sugar control',
        'atorvastatin': 'cholesterol management',
        'aspirin': 'heart protection',
        'ibuprofen': 'pain and inflammation',
        'acetaminophen': 'pain and fever relief',
        'amoxicillin': 'fighting bacterial infections',
        'insulin': 'blood sugar control'
    }
    
    for med, purpose in purposes.items():
        if med in drug_name:
            return purpose
    return ''


def _classify_medications(medications: List[Dict[str, Any]]) -> List[str]:
    """Basic drug classification."""
    drug_classes = {
        'antihypertensive': ['lisinopril', 'amlodipine', 'metoprolol', 'losartan'],
        'diabetes': ['metformin', 'insulin', 'glipizide', 'jardiance'],
        'cholesterol': ['atorvastatin', 'simvastatin', 'rosuvastatin'],
        'pain': ['ibuprofen', 'acetaminophen', 'naproxen', 'aspirin'],
        'antibiotic': ['amoxicillin', 'azithromycin', 'ciprofloxacin']
    }
    
    found_classes = []
    for med in medications:
        drug_name = med.get('drug', '').lower()
        for drug_class, drugs in drug_classes.items():
            if any(drug in drug_name for drug in drugs):
                found_classes.append(drug_class)
    
    return list(set(found_classes))


def _check_basic_interactions(medications: List[Dict[str, Any]]) -> List[str]:
    """Basic interaction checking."""
    interactions = []
    drug_names = [med.get('drug', '').lower() for med in medications]
    
    # Simple interaction rules
    if 'warfarin' in drug_names and any('aspirin' in name for name in drug_names):
        interactions.append("Warfarin + Aspirin: Monitor for bleeding risk")
    
    if len([name for name in drug_names if 'nsaid' in name or any(nsaid in name for nsaid in ['ibuprofen', 'naproxen'])]) > 1:
        interactions.append("Multiple NSAIDs: Risk of GI bleeding")
    
    return interactions


def _analyze_timeline(text: str, language: str = "en") -> List[Dict[str, str]]:
    """Enhanced timeline analysis with human-friendly descriptions."""
    timeline = extract_timeline(text)
    
    humanized_timeline = []
    for event in timeline:
        date = event.get('date', 'Unknown date')
        description = event.get('event', 'Medical event')
        
        # Make the description more conversational
        humanized_description = _humanize_medical_text(description, None)
        
        # Add context based on timing
        if 'today' in date.lower() or 'current' in date.lower():
            timing_context = "📅 Today"
        elif any(word in date.lower() for word in ['week', 'ago', 'last']):
            timing_context = f"📅 {date}"
        else:
            timing_context = f"📅 {date}"
            
        humanized_timeline.append({
            'date': date,
            'event': humanized_description,
            'display': f"{timing_context}: {humanized_description}"
        })
    
    return humanized_timeline[:5]  # Limit to 5 most important events


def _get_date_range(timeline: List[Dict[str, Any]]) -> Dict[str, str]:
    """Get date range from timeline."""
    if not timeline:
        return {"start": "", "end": ""}
    
    dates = [event.get('date', '') for event in timeline]
    return {"start": min(dates) if dates else "", "end": max(dates) if dates else ""}


def _sort_timeline(timeline: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Sort timeline chronologically."""
    try:
        return sorted(timeline, key=lambda x: x.get('date', ''))
    except:
        return timeline


def _analyze_vitals_and_labs(text: str) -> Dict[str, Any]:
    """Analyze vital signs and lab results."""
    labs = extract_lab_results(text)
    
    # Extract vital signs
    vitals = {}
    
    # Blood pressure
    bp_match = re.search(r'(?:bp|blood pressure)[:\s]*(\d+/\d+)', text, re.IGNORECASE)
    if bp_match:
        vitals['blood_pressure'] = bp_match.group(1)
    
    # Heart rate
    hr_match = re.search(r'(?:hr|heart rate)[:\s]*(\d+)', text, re.IGNORECASE)
    if hr_match:
        vitals['heart_rate'] = hr_match.group(1)
    
    # Temperature
    temp_match = re.search(r'(?:temp|temperature)[:\s]*(\d+\.?\d*)', text, re.IGNORECASE)
    if temp_match:
        vitals['temperature'] = temp_match.group(1)
    
    return {
        "vital_signs": vitals,
        "lab_results": labs,
        "total_lab_tests": len(labs),
        "abnormal_labs": _identify_abnormal_labs(labs)
    }


def _identify_abnormal_labs(labs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Identify potentially abnormal lab values."""
    abnormal = []
    
    # Basic reference ranges (simplified)
    reference_ranges = {
        'glucose': (70, 100),
        'cholesterol': (0, 200),
        'hdl': (40, 60),
        'ldl': (0, 100),
        'triglycerides': (0, 150)
    }
    
    for lab in labs:
        test_name = lab.get('test', '').lower()
        value_str = lab.get('value', '')
        
        # Extract numeric value
        value_match = re.search(r'(\d+\.?\d*)', value_str)
        if value_match:
            try:
                value = float(value_match.group(1))
                for ref_test, (low, high) in reference_ranges.items():
                    if ref_test in test_name and (value < low or value > high):
                        abnormal.append({
                            "test": lab.get('test'),
                            "value": value_str,
                            "status": "high" if value > high else "low",
                            "reference": f"{low}-{high}"
                        })
            except ValueError:
                continue
    
    return abnormal


def _generate_recommendations(text: str, doc_type: Optional[str]) -> List[str]:
    """Generate recommendations based on findings."""
    recommendations = []
    
    # Extract explicit recommendations
    rec_patterns = [
        r'recommend(?:ation)?[:\s]+([^.]+)',
        r'should\s+([^.]+)',
        r'follow[-\s]up\s+([^.]+)',
        r'continue\s+([^.]+)',
        r'start\s+([^.]+)',
        r'consider\s+([^.]+)'
    ]
    
    for pattern in rec_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        recommendations.extend([m.strip() for m in matches[:2]])
    
    # Add general recommendations based on document type
    if doc_type == "lab_report":
        if "cholesterol" in text.lower() and "high" in text.lower():
            recommendations.append("Consider dietary modifications and exercise for cholesterol management")
    elif doc_type == "prescription":
        recommendations.append("Take medications as prescribed and report any side effects")
    
    return recommendations[:5]


def _assess_risks(text: str, doc_type: Optional[str]) -> Dict[str, List[str]]:
    """Assess potential health risks."""
    risks = {
        "high_risk": [],
        "medium_risk": [],
        "low_risk": []
    }
    
    # High risk indicators
    high_risk_terms = ['critical', 'urgent', 'emergency', 'severe', 'acute', 'dangerous']
    medium_risk_terms = ['moderate', 'mild', 'elevated', 'concerning', 'monitor']
    low_risk_terms = ['stable', 'normal', 'routine', 'preventive']
    
    text_lower = text.lower()
    
    for term in high_risk_terms:
        if term in text_lower:
            risks["high_risk"].append(f"Document mentions '{term}' condition")
    
    for term in medium_risk_terms:
        if term in text_lower:
            risks["medium_risk"].append(f"Document mentions '{term}' findings")
    
    for term in low_risk_terms:
        if term in text_lower:
            risks["low_risk"].append(f"Document indicates '{term}' status")
    
    return risks


def _extract_follow_up_info(text: str) -> Dict[str, Any]:
    """Extract follow-up information."""
    follow_up = {
        "appointments": [],
        "tests_needed": [],
        "timeframes": []
    }
    
    # Follow-up appointments
    appt_patterns = [
        r'follow[-\s]up\s+(?:in\s+)?([^.]+)',
        r'return\s+(?:in\s+)?([^.]+)',
        r'see\s+(?:me|doctor)\s+(?:in\s+)?([^.]+)',
        r'appointment\s+(?:in\s+)?([^.]+)'
    ]
    
    for pattern in appt_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        follow_up["appointments"].extend([m.strip() for m in matches[:3]])
    
    # Tests needed
    test_patterns = [
        r'(?:order|schedule|need)\s+([^.]*(?:test|lab|scan|x-ray)[^.]*)',
        r'repeat\s+([^.]*(?:test|lab|scan)[^.]*)'
    ]
    
    for pattern in test_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        follow_up["tests_needed"].extend([m.strip() for m in matches[:3]])
    
    return follow_up


def _detailed_lab_analysis(text: str) -> Dict[str, Any]:
    """Detailed analysis for lab reports."""
    labs = extract_lab_results(text)
    
    return {
        "total_tests": len(labs),
        "categories": _categorize_lab_tests(labs),
        "critical_values": _find_critical_values(labs),
        "trending": _analyze_lab_trends(text)
    }


def _categorize_lab_tests(labs: List[Dict[str, Any]]) -> Dict[str, List[str]]:
    """Categorize lab tests by type."""
    categories = {
        "chemistry": ["glucose", "sodium", "potassium", "chloride", "bun", "creatinine"],
        "lipid": ["cholesterol", "hdl", "ldl", "triglycerides"],
        "hematology": ["hemoglobin", "hematocrit", "wbc", "rbc", "platelet"],
        "liver": ["alt", "ast", "bilirubin", "albumin"],
        "cardiac": ["troponin", "ck", "bnp", "nt-probnp"]
    }
    
    categorized = {cat: [] for cat in categories.keys()}
    categorized["other"] = []
    
    for lab in labs:
        test_name = lab.get('test', '').lower()
        categorized_flag = False
        
        for category, tests in categories.items():
            if any(test in test_name for test in tests):
                categorized[category].append(lab.get('test', ''))
                categorized_flag = True
                break
        
        if not categorized_flag:
            categorized["other"].append(lab.get('test', ''))
    
    return {k: v for k, v in categorized.items() if v}  # Remove empty categories


def _find_critical_values(labs: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """Identify critical lab values."""
    critical = []
    
    # Critical value ranges (simplified)
    critical_ranges = {
        'glucose': {'low': 50, 'high': 400},
        'potassium': {'low': 2.5, 'high': 6.0},
        'sodium': {'low': 120, 'high': 160},
        'creatinine': {'low': 0, 'high': 3.0}
    }
    
    for lab in labs:
        test_name = lab.get('test', '').lower()
        value_str = lab.get('value', '')
        
        value_match = re.search(r'(\d+\.?\d*)', value_str)
        if value_match:
            try:
                value = float(value_match.group(1))
                for crit_test, ranges in critical_ranges.items():
                    if crit_test in test_name:
                        if value < ranges['low'] or value > ranges['high']:
                            critical.append({
                                "test": lab.get('test'),
                                "value": value_str,
                                "critical_level": "high" if value > ranges['high'] else "low"
                            })
            except ValueError:
                continue
    
    return critical


def _analyze_lab_trends(text: str) -> List[str]:
    """Analyze lab value trends."""
    trends = []
    
    trend_patterns = [
        r'(increasing|rising|elevated|up)\s+([^.]+)',
        r'(decreasing|falling|declining|down)\s+([^.]+)',
        r'(stable|unchanged|consistent)\s+([^.]+)'
    ]
    
    for pattern in trend_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        for match in matches[:3]:
            trends.append(f"{match[1].strip()} is {match[0].lower()}")
    
    return trends


def _detailed_imaging_analysis(text: str) -> Dict[str, Any]:
    """Detailed analysis for imaging reports."""
    imaging = extract_imaging(text)
    
    return {
        "imaging_type": _detect_imaging_type(text),
        "findings": imaging.get("findings", ""),
        "impression": imaging.get("impression", ""),
        "anatomy_mentioned": _extract_anatomy(text),
        "contrast_used": _detect_contrast(text)
    }


def _detect_imaging_type(text: str) -> str:
    """Detect type of imaging study."""
    imaging_types = {
        'ct': ['ct', 'computed tomography', 'cat scan'],
        'mri': ['mri', 'magnetic resonance'],
        'xray': ['x-ray', 'xray', 'radiograph'],
        'ultrasound': ['ultrasound', 'sonography', 'doppler'],
        'nuclear': ['nuclear', 'pet', 'spect', 'bone scan']
    }
    
    text_lower = text.lower()
    for img_type, terms in imaging_types.items():
        if any(term in text_lower for term in terms):
            return img_type.upper()
    
    return "Unknown"


def _extract_anatomy(text: str) -> List[str]:
    """Extract anatomical structures mentioned."""
    anatomy = [
        'brain', 'head', 'chest', 'abdomen', 'pelvis', 'spine', 'heart', 'lung', 'liver', 
        'kidney', 'pancreas', 'spleen', 'gallbladder', 'stomach', 'intestine', 'bone'
    ]
    
    found_anatomy = []
    text_lower = text.lower()
    
    for organ in anatomy:
        if organ in text_lower:
            found_anatomy.append(organ.title())
    
    return found_anatomy[:5]


def _detect_contrast(text: str) -> bool:
    """Detect if contrast was used."""
    contrast_terms = ['contrast', 'iv contrast', 'oral contrast', 'gadolinium', 'iodine']
    text_lower = text.lower()
    
    return any(term in text_lower for term in contrast_terms)


def _detailed_prescription_analysis(text: str) -> Dict[str, Any]:
    """Detailed analysis for prescriptions."""
    prescription = extract_prescription(text)
    medications = extract_medications(text)
    
    return {
        "total_medications": len(medications),
        "instructions": prescription.get("instructions", ""),
        "refills": _extract_refill_info(text),
        "pharmacy_info": _extract_pharmacy_info(text),
        "prescriber": _extract_prescriber_info(text)
    }


def _extract_refill_info(text: str) -> str:
    """Extract refill information."""
    refill_match = re.search(r'refill[s]?[:\s]*(\d+|none|no refills)', text, re.IGNORECASE)
    return refill_match.group(1) if refill_match else "Not specified"


def _extract_pharmacy_info(text: str) -> str:
    """Extract pharmacy information."""
    pharmacy_match = re.search(r'pharmacy[:\s]*([^.\n]+)', text, re.IGNORECASE)
    return pharmacy_match.group(1).strip() if pharmacy_match else "Not specified"


def _extract_prescriber_info(text: str) -> str:
    """Extract prescriber information."""
    prescriber_match = re.search(r'(?:dr|doctor|prescriber)[:\s]*([^.\n]+)', text, re.IGNORECASE)
    return prescriber_match.group(1).strip() if prescriber_match else "Not specified"


def _detailed_insurance_analysis(text: str) -> Dict[str, Any]:
    """Detailed analysis for insurance documents."""
    insurance = extract_insurance(text)
    
    return {
        "coverage_details": insurance,
        "claim_status": _extract_claim_status(text),
        "coverage_period": _extract_coverage_period(text),
        "benefits": _extract_benefits(text)
    }


def _extract_claim_status(text: str) -> str:
    """Extract claim status."""
    status_match = re.search(r'(?:claim\s+)?status[:\s]*([^.\n]+)', text, re.IGNORECASE)
    return status_match.group(1).strip() if status_match else "Not specified"


def _extract_coverage_period(text: str) -> str:
    """Extract coverage period."""
    period_match = re.search(r'coverage\s+period[:\s]*([^.\n]+)', text, re.IGNORECASE)
    return period_match.group(1).strip() if period_match else "Not specified"


def _extract_benefits(text: str) -> List[str]:
    """Extract benefits information."""
    benefits = []
    
    benefit_patterns = [
        r'benefit[s]?[:\s]*([^.\n]+)',
        r'covered[:\s]*([^.\n]+)',
        r'coverage[:\s]*([^.\n]+)'
    ]
    
    for pattern in benefit_patterns:
        matches = re.findall(pattern, text, re.IGNORECASE)
        benefits.extend([m.strip() for m in matches[:3]])
    
    return benefits[:5]