from typing import Any, Dict, List, Tuple


def _join_name(name: Dict[str, Any]) -> str:
    given = " ".join(name.get("given", []) or [])
    family = name.get("family") or ""
    full = (given + " " + family).strip()
    return full


def _extract_patient(resource: Dict[str, Any]) -> str:
    names = resource.get("name") or []
    if names:
        return _join_name(names[0])
    return ""


def _extract_text_from_resource(resource: Dict[str, Any]) -> str:
    rtype = resource.get("resourceType") or resource.get("type")
    if rtype == "Patient":
        patient_name = _extract_patient(resource)
        if patient_name:
            return f"Patient: {patient_name}"
        return "Patient"
    if rtype in ("Observation", "Condition", "AllergyIntolerance"):
        code = resource.get("code", {}).get("text") or ""
        note = " ".join([n.get("text", "") for n in resource.get("note", [])])
        return " ".join([s for s in [rtype, code, note] if s])
    if rtype in ("MedicationRequest", "MedicationStatement"):
        med_text = ""
        med = resource.get("medicationCodeableConcept", {})
        if med:
            med_text = med.get("text") or ""
        dosage = resource.get("dosageInstruction", [])
        dose_texts: List[str] = []
        for d in dosage:
            t = d.get("text")
            if t:
                dose_texts.append(t)
        return " ".join([s for s in ["Medication", med_text, "; ".join(dose_texts)] if s])
    if rtype in ("Encounter", "Procedure"):
        period = resource.get("period", {})
        start = period.get("start") or ""
        end = period.get("end") or ""
        return " ".join([rtype, start, end]).strip()
    if rtype in ("DocumentReference", "Composition"):
        text = resource.get("text", {}).get("div") or resource.get("text", {}).get("status") or ""
        return f"{rtype} {text}".strip()
    return resource.get("text", {}).get("div") or ""


def _extract_medications_from_bundle(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    meds: List[Dict[str, Any]] = []
    for entry in bundle.get("entry", []) or []:
        resource = entry.get("resource") or {}
        rtype = resource.get("resourceType")
        if rtype in ("MedicationRequest", "MedicationStatement"):
            med_cc = resource.get("medicationCodeableConcept", {})
            med_text = med_cc.get("text") or ""
            dose = None
            freq = None
            for d in resource.get("dosageInstruction", []) or []:
                if not dose and d.get("text"):
                    dose = d["text"]
            meds.append({"drug": med_text or "Medication", "dose": dose, "frequency": freq})
    return meds


def _extract_timeline_from_bundle(bundle: Dict[str, Any]) -> List[Dict[str, Any]]:
    events: List[Dict[str, Any]] = []
    for entry in bundle.get("entry", []) or []:
        resource = entry.get("resource") or {}
        rtype = resource.get("resourceType")
        if rtype in ("Encounter", "Procedure", "Observation"):
            date = resource.get("effectiveDateTime") or resource.get("issued")
            if not date and "period" in resource:
                date = resource["period"].get("start")
            context = _extract_text_from_resource(resource)
            if date or context:
                events.append({"date": date, "context": context})
    return events


def parse_fhir(payload: Dict[str, Any]) -> Tuple[str, Dict[str, Any]]:
    if not isinstance(payload, dict):
        raise ValueError("FHIR payload must be a JSON object")

    text_parts: List[str] = []
    metadata: Dict[str, Any] = {"resourceType": payload.get("resourceType")}

    if payload.get("resourceType") == "Bundle":
        for entry in payload.get("entry", []) or []:
            resource = entry.get("resource") or {}
            t = _extract_text_from_resource(resource)
            if t:
                text_parts.append(t)
        metadata["medications"] = _extract_medications_from_bundle(payload)
        metadata["timeline"] = _extract_timeline_from_bundle(payload)
    else:
        text_parts.append(_extract_text_from_resource(payload))

    text = "\n".join([t for t in text_parts if t])
    return text, metadata



