# ==============================================================================
# ARCHIVO: standardization.py — SERVICIO DE ESTANDARIZACIÓN DE CARGA PORT-MAS v3.0
# CONTIENE: INTEGRACIÓN CON GEMINI 1.5 FLASH PARA CLASIFICACIÓN HS-6 Y CIIU
# SIRVE PARA: CONVERTIR DESCRIPCIONES RAW DE BILL OF LADING EN CÓDIGOS ARANCELARIOS
# ==============================================================================
import os
import json
import google.genai as genai
from pydantic import BaseModel
from typing import Optional, List

# Configuración de Gemini 1.5 Flash - Modo Resiliencia
def configure_gemini():
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key or "PLACEHOLDER" in api_key:
        print("--- [WARNING] --- GEMINI_API_KEY no encontrada. SAE en modo MOCK.")
        return None
    try:
        # Nueva API: crear cliente directamente
        client = genai.Client(api_key=api_key)
        return client
    except Exception as e:
        print(f"--- [ERROR] --- Fallo en GenAI Config: {e}")
        return None

class CargoStandardization(BaseModel):
    hs_code: str
    description: str
    ciiu_code: Optional[str]
    confidence_score: float
    reasoning: str

STANDARDIZATION_PROMPT = """
PORT-MAS v3.0 // ANALYZER
Descripción: {description}
Retorna JSON: {{hs_code, description, ciiu_code, confidence_score, reasoning}}
"""

class StandardizationService:
    def __init__(self):
        self.client = configure_gemini()
        self.is_active = self.client is not None
        if self.is_active:
            try:
                self.model = 'gemini-1.5-flash'
            except Exception as e:
                print(f"--- [WARNING] --- Error configurando modelo Gemini: {e}. Usando modo MOCK.")
                self.is_active = False
                self.model = None
        else:
            self.model = None

    async def standardize(self, raw_description: str) -> CargoStandardization:
        if not self.is_active:
            # MOCK TÁCTICO: Clasificación heurística (Resiliencia)
            return CargoStandardization(
                hs_code="847130" if "machinery" in raw_description.lower() else "000000",
                description=raw_description,
                ciiu_code="2620",
                confidence_score=0.5,
                reasoning="Clasificación heurística (Modo Resiliencia - API Key Faltante o Error de API)"
            )

        prompt = STANDARDIZATION_PROMPT.format(description=raw_description)
        try:
            response = self.client.models.generate_content(
                model=self.model,
                contents=prompt,
                config={
                    "response_mime_type": "application/json"
                }
            )
            data = json.loads(response.text)
            return CargoStandardization(**data)
        except Exception as e:
            return CargoStandardization(
                hs_code="999999",
                description=raw_description,
                ciiu_code=None,
                confidence_score=0.0,
                reasoning=f"Error en IA: {str(e)}"
            )
