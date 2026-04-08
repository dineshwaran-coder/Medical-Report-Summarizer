import re
from typing import List, Dict, Any


# Medication pattern: allow multi-word drug names and broader units (mg, mcg, g, mL, IU, units)
# Examples matched: "Lisinopril 10mg", "Metformin 500 mg", "Vitamin D3 1000 IU", "Atorvastatin 20 mg"
MED_PATTERN = re.compile(
    r"(?:^|[^\w])(?:[-*•]\s*)?(?P<drug>[A-Za-z][a-zA-Z0-9\-]*(?:\s+[A-Za-z][a-zA-Z0-9\-]+){0,4})\s*"
    r"(?:[:\-–,]?\s*)?(?:\(\s*)?(?P<dosage>\d+(?:\.\d+)?\s*(?:mg|mcg|µg|ug|g|ml|mL|units?|iu|IU))\)?",
    re.IGNORECASE,
)

# Frequency patterns: include common schedules and abbreviations
FREQ_PATTERN = re.compile(
    r"\b("
    r"bid|tid|qid|od|bd|tds|qod|q\d+h|q\s*\d+\s*h|q\d+d|"
    r"daily|once daily|once a day|twice daily|thrice daily|three times (?:a )?day|"
    r"weekly|once|twice|at bedtime|bedtime|qhs|hs|nocte|prn|as needed|"
    r"every\s*\d+\s*(?:hours|hrs|h|days|d)|morning|night|qam|qpm|po"
    r")\b",
    re.IGNORECASE,
)


def extract_medications(text: str) -> List[Dict[str, Any]]:
    medications: List[Dict[str, Any]] = []
    seen = set()
    
    # Look for medication lines in the report
    lines = text.split('\n')
    in_meds_section = False
    
    # More comprehensive medication section headers
    med_section_patterns = [
        r'\b(current medications?|medication list|medications|rx|prescription|drug therapy|pharmacy)\b',
        r'\b(meds|meds list|current rx)\b',
        r'\b(medication history|medication record)\b'
    ]
    
    # Section exit patterns
    exit_patterns = [
        r'\b(allerg(?:y|ies)|past medical history|assessment|plan|exam|vitals|chief complaint|history|diagnosis)\b',
        r'\b(laboratory|lab results|imaging|studies|procedures)\b',
        r'\b(social history|family history|review of systems)\b'
    ]
    
    # Comprehensive drug name database
    drug_names = [
        # Common medications
        'acetaminophen', 'tylenol', 'ibuprofen', 'advil', 'motrin', 'aspirin', 'ecotrin',
        'lisinopril', 'zestril', 'prinivil', 'metformin', 'glucophage', 'atorvastatin', 'lipitor',
        'simvastatin', 'zocor', 'rosuvastatin', 'crestor', 'amoxicillin', 'amoxil', 'augmentin',
        'azithromycin', 'zithromax', 'ciprofloxacin', 'cipro', 'prednisone', 'hydrochlorothiazide',
        'hydrodiuril', 'insulin', 'glipizide', 'glucotrol', 'metoprolol', 'lopressor', 'toprol',
        'albuterol', 'ventolin', 'proventil', 'omeprazole', 'prilosec', 'sertraline', 'zoloft',
        'fluoxetine', 'prozac', 'atorvastatin', 'lipitor', 'warfarin', 'coumadin',
        'levothyroxine', 'synthroid', 'amlodipine', 'norvasc', 'losartan', 'cozaar',
        'gabapentin', 'neurontin', 'hydrocodone', 'vicodin', 'oxycodone', 'percocet',
        'tramadol', 'ultram', 'diazepam', 'valium', 'lorazepam', 'ativan', 'alprazolam', 'xanax',
        'zolpidem', 'ambien', 'furosemide', 'lasix', 'atorvastatin', 'simvastatin',
        'metoprolol', 'propranolol', 'carvedilol', 'digoxin', 'lanoxin', 'spironolactone',
        'aldactone', 'clopidogrel', 'plavix', 'tamsulosin', 'flomax', 'sildenafil', 'viagra',
        'tadalafil', 'cialis', 'montelukast', 'singulair', 'fluticasone', 'flovent', 'albuterol',
        'salbutamol', 'budesonide', 'pulmicort', 'tiotropium', 'spiriva', 'ipratropium', 'atrovent',
        'glyburide', 'diabeta', 'glimepiride', 'amaryl', 'pioglitazone', 'actos', 'sitagliptin',
        'januvia', 'exenatide', 'byetta', 'liraglutide', 'victoza', 'sitagliptin', 'janumet'
    ]
    
    for line_num, line in enumerate(lines):
        line_stripped = line.strip()
        
        # Check if we're entering a medications section
        if any(re.search(pattern, line_stripped, re.IGNORECASE) for pattern in med_section_patterns):
            in_meds_section = True
            continue
            
        # Check if we've moved to a different section
        if in_meds_section and any(re.search(pattern, line_stripped, re.IGNORECASE) for pattern in exit_patterns):
            in_meds_section = False
            
        # Extract medications with broader criteria
        should_extract = False
        
        # 1. If we're in a medications section
        if in_meds_section and len(line_stripped) > 3:
            should_extract = True
        
        # 2. If line starts with bullet/number and looks like medication
        elif (line_stripped.startswith(('-', '•', '*', '1.', '2.', '3.', '4.', '5.', '6.', '7.', '8.', '9.')) and 
              len(line_stripped) > 5):
            should_extract = True
        
        # 3. If line contains medication indicators anywhere in text
        elif (re.search(r'\b(mg|mcg|g|ml|units?|iu)\b', line_stripped, re.IGNORECASE) and
              len(line_stripped.split()) >= 2):
            should_extract = True
        
        # 4. If line contains known drug names
        elif any(drug.lower() in line_stripped.lower() for drug in drug_names):
            should_extract = True
        
        if should_extract:
            # Clean up the line but keep the original formatting
            clean_line = re.sub(r'^[-•*\d.\s]+', '', line_stripped).strip()
            
            # Skip empty lines or lines that are too short
            if len(clean_line) < 3:
                continue
            
            # Skip lines that are clearly not medications
            non_med_patterns = [
                r'\b(allergy|allergies|reaction|side effect|adverse)\b',
                r'\b(none|no medications|not applicable|n/a)\b',
                r'\b(laboratory|lab|test|result|normal|abnormal)\b'
            ]
            
            if any(re.search(pattern, clean_line, re.IGNORECASE) for pattern in non_med_patterns):
                continue
            
            # Extract structured information
            med_info = {
                "original_text": line_stripped,
                "clean_text": clean_line,
                "display_text": clean_line,
                "line_number": line_num + 1
            }
            
            # Extract dosage
            dosage_patterns = [
                r'\d+(?:\.\d+)?\s*(?:mg|mcg|g|ml|units?|iu)',
                r'\d+/\d+\s*(?:ml|units?)',
                r'\d+\s*mg/\d+\s*ml',
                r'\d+(?:\.\d+)?\s*%?\s*(?:cream|ointment|gel|solution)'
            ]
            
            for pattern in dosage_patterns:
                match = re.search(pattern, clean_line, re.IGNORECASE)
                if match:
                    med_info["dosage"] = match.group(0)
                    break
            
            # Extract frequency/route
            freq_route_patterns = [
                r'\b(bid|tid|qid|od|daily|once|twice|at bedtime|prn|as needed|qhs|hs)\b',
                r'\b(po|iv|im|sc|topical|sl|inh|neb|pr|od)\b',
                r'\b(q[hsd]|q\d+h|q\d+d|every\s*\d+\s*(?:hours|hrs|h|days|d))\b',
                r'\b(morning|night|noon|evening|am|pm)\b'
            ]
            
            for pattern in freq_route_patterns:
                match = re.search(pattern, clean_line, re.IGNORECASE)
                if match:
                    med_info["frequency_route"] = match.group(0)
                    break
            
            # Avoid duplicates using normalized text
            key = re.sub(r'\s+', ' ', clean_line.lower())
            if key not in seen:
                seen.add(key)
                medications.append(med_info)
    
    return medications


DATE_PATTERN = re.compile(r"\b(\d{4}-\d{2}-\d{2}|\d{2}/\d{2}/\d{4})\b")


def extract_timeline(text: str) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for m in DATE_PATTERN.finditer(text):
        context = text[max(0, m.start()-60): m.end()+60]
        events.append({
            "date": m.group(0),
            "context": context.strip(),
        })
    return events


LAB_LINE = re.compile(r"^(?P<test>[A-Za-z][A-Za-z0-9 \-/()%]+?)\s{2,,}(?P<value>[-+]?\d+(?:\.\d+)?\s*[A-Za-z/%]*)\s{1,,}(?P<range>\d+(?:\.\d+)?\s*[-–]\s*\d+(?:\.\d+)?\s*[A-Za-z/%]*)?", re.MULTILINE)
ALT_LAB_COLON = re.compile(r"(?P<test>[A-Za-z][A-Za-z0-9 \-/()%]+?):\s*(?P<value>[-+]?\d+(?:\.\d+)?\s*[A-Za-z/%]*)\s*(?:\((?P<range>[^)]+)\))?")


def extract_lab_results(text: str) -> List[Dict[str, Any]]:
    labs: List[Dict[str, Any]] = []
    for m in LAB_LINE.finditer(text):
        labs.append({
            "test": m.group("test").strip(),
            "value": m.group("value").strip(),
            "ref_range": (m.group("range") or "").strip() or None,
        })
    for m in ALT_LAB_COLON.finditer(text):
        labs.append({
            "test": m.group("test").strip(),
            "value": m.group("value").strip(),
            "ref_range": (m.group("range") or "").strip() or None,
        })
    return labs


IMPRESSION = re.compile(r"impression\s*:\s*(?P<imp>.+)", re.IGNORECASE | re.DOTALL)
FINDINGS = re.compile(r"findings\s*:\s*(?P<find>.+?)\n\s*impression|findings\s*:\s*(?P<find_end>.+)", re.IGNORECASE | re.DOTALL)


def extract_imaging(text: str) -> Dict[str, Any]:
    imaging: Dict[str, Any] = {}
    m_imp = IMPRESSION.search(text)
    if m_imp:
        imaging["impression"] = m_imp.group("imp").strip()
    m_find = FINDINGS.search(text)
    if m_find:
        imaging["findings"] = (m_find.group("find") or m_find.group("find_end") or "").strip()
    return imaging


PRESC_SIG = re.compile(r"sig\s*:\s*(?P<sig>.+)", re.IGNORECASE)


def extract_prescription(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    m = PRESC_SIG.search(text)
    if m:
        out["instructions"] = m.group("sig").strip()
    return out


INSURANCE_FIELDS = [
    (re.compile(r"policy number\s*[:#]?\s*(?P<val>\w+)", re.IGNORECASE), "policy_number"),
    (re.compile(r"member id\s*[:#]?\s*(?P<val>\w+)", re.IGNORECASE), "member_id"),
    (re.compile(r"claim number\s*[:#]?\s*(?P<val>\w+)", re.IGNORECASE), "claim_number"),
    (re.compile(r"coverage\s*[:]?\s*(?P<val>.+)", re.IGNORECASE), "coverage"),
    (re.compile(r"payer|insurer\s*[:]?\s*(?P<val>.+)", re.IGNORECASE), "payer"),
    (re.compile(r"co[-\s]?pay\s*[:]?\s*(?P<val>.+)", re.IGNORECASE), "copay"),
    (re.compile(r"deductible\s*[:]?\s*(?P<val>.+)", re.IGNORECASE), "deductible"),
]


def extract_insurance(text: str) -> Dict[str, Any]:
    out: Dict[str, Any] = {}
    for regex, key in INSURANCE_FIELDS:
        m = regex.search(text)
        if m and m.group("val"):
            out[key] = m.group("val").strip()
    return out


