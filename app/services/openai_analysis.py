"""
OpenAI-powered analysis service for enhanced medication extraction and summarization.
"""
import json
import re
from typing import List, Dict, Any, Optional
from ..config import get_settings

settings = get_settings()

# Try to import OpenAI, but make it optional
try:
    from openai import OpenAI
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False
    print("OpenAI library not installed. Run: pip install openai")


class OpenAIAnalyzer:
    def __init__(self):
        self.client = None
        self.enabled = False
        
        if OPENAI_AVAILABLE and settings.openai_api_key:
            try:
                self.client = OpenAI(api_key=settings.openai_api_key)
                self.enabled = settings.use_openai
                print("OpenAI analyzer initialized")
            except Exception as e:
                print(f"Failed to initialize OpenAI: {e}")
        else:
            if not OPENAI_AVAILABLE:
                print("OpenAI library not available")
            elif not settings.openai_api_key:
                print("OpenAI API key not configured")
    
    def is_enabled(self) -> bool:
        return self.enabled and self.client is not None
    
    def extract_medications_with_ai(self, text: str) -> List[Dict[str, Any]]:
        """Use OpenAI to extract medications with high accuracy."""
        if not self.is_enabled():
            return []
        
        try:
            prompt = f"""
Extract all medications from the following medical text. Return as JSON array with:
- medication_text: exact medication text as written
- drug_name: just the drug name
- dosage: strength and amount
- frequency: how often to take
- route: how to take (PO, IV, etc.)

Text:
{text}

Return only valid JSON array:
"""
            
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a medical expert extracting medication information. Return only valid JSON."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.1
            )
            
            result = response.choices[0].message.content.strip()
            
            # Clean up the response
            if result.startswith("```json"):
                result = result.replace("```json", "").replace("```", "").strip()
            
            medications = json.loads(result)
            
            # Ensure proper structure
            formatted_meds = []
            for med in medications:
                formatted_med = {
                    "original_text": med.get("medication_text", ""),
                    "clean_text": med.get("medication_text", ""),
                    "display_text": med.get("medication_text", ""),
                    "drug_name": med.get("drug_name", ""),
                    "dosage": med.get("dosage", ""),
                    "frequency_route": f"{med.get('frequency', '')} {med.get('route', '')}".strip(),
                    "source": "openai"
                }
                formatted_meds.append(formatted_med)
            
            return formatted_meds
            
        except Exception as e:
            print(f"OpenAI medication extraction failed: {e}")
            return []
    
    def generate_summary_with_ai(self, text: str, doc_type: str = "medical_report") -> str:
        """Use OpenAI to generate accurate medical summary."""
        if not self.is_enabled():
            return ""
        
        try:
            prompt = f"""
Generate a concise, accurate medical summary for the following {doc_type}. Include:
- Patient information (name, age, gender if available)
- Key diagnoses/conditions
- Current medications (list them)
- Important findings or recommendations
- Follow-up instructions

Be accurate and only include information present in the text. Keep it under 200 words.

Text:
{text}

Summary:
"""
            
            response = self.client.chat.completions.create(
                model=settings.openai_model,
                messages=[
                    {"role": "system", "content": "You are a medical professional creating accurate summaries. Only use information from the provided text."},
                    {"role": "user", "content": prompt}
                ],
                temperature=0.3
            )
            
            summary = response.choices[0].message.content.strip()
            return summary
            
        except Exception as e:
            print(f"OpenAI summary generation failed: {e}")
            return ""


# Global instance
ai_analyzer = OpenAIAnalyzer()
