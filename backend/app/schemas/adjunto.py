# ═══════════════════════════════════════════════════════════
# app/schemas/adjunto.py — Esquemas Pydantic de Adjuntos de Consulta
# HCE-MedPro v2.0
#
# Subsistema transversal a todas las especialidades.
# Permite al especialista adjuntar imágenes / imagenología / documentos
# directamente al registro de la consulta.
# ═══════════════════════════════════════════════════════════
from pydantic import BaseModel, Field
from typing import Optional, Any
from uuid import UUID
from datetime import datetime


class AdjuntoConsultaMetadata(BaseModel):
    """Metadatos clínicos opcionales del adjunto."""
    cuadrante: Optional[str] = Field(None, max_length=100, examples=["CSE", "CSI"])
    lateralidad: Optional[str] = Field(None, pattern="^(Derecha|Izquierda|Bilateral)$")
    fecha_estudio: Optional[datetime] = None
    hallazgo: Optional[str] = Field(None, max_length=500)
    modalidad: Optional[str] = Field(None, max_length=20, examples=["US", "MG", "RM", "CR"])


class AdjuntoUploadResponse(BaseModel):
    """Respuesta tras subir un adjunto."""
    id: UUID
    id_consulta: UUID
    nombre_original: str
    mime_type: str
    categoria: str
    tamano_bytes: int
    descripcion: Optional[str] = None
    metadatos_clinicos: Optional[dict[str, Any]] = None
    checksum_sha256: str
    creado_por: str
    created_at: datetime

    class Config:
        from_attributes = True


class AdjuntoConsultaResponse(BaseModel):
    """Respuesta cuando se lista o se obtiene la info de un adjunto (sin binario)."""
    id: UUID
    id_consulta: UUID
    nombre_original: str
    mime_type: str
    categoria: str
    descripcion: Optional[str] = None
    metadatos_clinicos: Optional[dict[str, Any]] = None
    tamano_bytes: int
    checksum_sha256: str
    activo: bool
    creado_por: Optional[str] = None
    created_at: datetime

    class Config:
        from_attributes = True


class AdjuntoUpdateRequest(BaseModel):
    """Actualización parcial: solo metadatos/descripcion (no binario)."""
    descripcion: Optional[str] = Field(None, max_length=500)
    categoria: Optional[str] = Field(
        None,
        pattern="^(imagenologia|fotografia_clinica|colposcopia|ecografia|radiografia|documento|firma_consentimiento|laboratorio|otro)$",
    )
    metadatos_clinicos: Optional[AdjuntoConsultaMetadata] = None
