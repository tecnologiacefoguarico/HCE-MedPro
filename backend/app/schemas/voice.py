# app/schemas/voice.py — Esquemas para el subsistema de voz

from pydantic import BaseModel, Field
from typing import Optional, List, Dict, Any

class VoiceTranscribeResponse(BaseModel):
    """Respuesta del endpoint /voice/transcribir"""
    texto: str = Field(..., description="Texto completo transcrito")
    segmentos: List[dict] = Field(default_factory=list, description="Segmentos del audio")
    idioma: Optional[str] = Field(None, description="Idioma detectado")

class VoiceExtractRequest(BaseModel):
    """Solicitud para extraer datos estructurados a partir de texto"""
    texto: str = Field(..., description="Texto a procesar para extracción")
    especialidad: str = Field(..., description="Especialidad de la consulta (Mastología, Cirugía General, Ginecología y Obstetricia)")

class VoiceExtractResponse(BaseModel):
    """Respuesta del endpoint /voice/extraer"""
    campos_extraidos: Dict[str, Any] = Field(default_factory=dict, description="Campos sugeridos extraídos del texto")
