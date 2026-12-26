# ═══════════════════════════════════════════════════════════
# app/schemas/pacs.py — Esquemas de Validación PACS
# HCE-MedPro v2.0
# ═══════════════════════════════════════════════════════════
from pydantic import BaseModel, Field
from datetime import datetime
from typing import Optional, List
import uuid

class AsociarEstudioRequest(BaseModel):
    """Esquema para solicitar la asociación de un estudio PACS a una consulta del HCE."""
    orthanc_study_id: str = Field(
        ..., 
        description="Identificador único del estudio en el servidor Orthanc PACS.",
        examples=["47a329de-1fcf6c7d-8959f635-bb2a4a35-1a2c3d4e"]
    )
    notas: Optional[str] = Field(
        None, 
        description="Notas adicionales sobre la asociación del estudio.",
        examples=["Se observa nódulo en cuadrante superior externo."]
    )

class EstudioDICOMResponse(BaseModel):
    """Esquema de respuesta para un estudio DICOM ya asociado a una consulta."""
    id: uuid.UUID
    id_consulta: uuid.UUID
    orthanc_study_id: str
    study_instance_uid: str
    modalidad: Optional[str] = None
    descripcion_estudio: Optional[str] = None
    fecha_estudio: Optional[datetime] = None
    notas: Optional[str] = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True

class EstudioPACSInfo(BaseModel):
    """Esquema que representa la información de un estudio retornado directamente por el PACS."""
    orthanc_id: str
    study_instance_uid: str
    study_date: Optional[str] = None
    study_time: Optional[str] = None
    study_description: Optional[str] = None
    modalities: Optional[str] = None
    number_of_series: int
    patient_id_dicom: Optional[str] = None
    patient_name: Optional[str] = None
    referring_physician: Optional[str] = None
    ohif_url: Optional[str] = None

class PACSListResponse(BaseModel):
    """Esquema de respuesta para el listado de estudios de un paciente en el PACS."""
    cedula: str
    total_estudios: int
    estudios: List[EstudioPACSInfo]

class PACSHashViewerResponse(BaseModel):
    """Esquema de respuesta para la URL de OHIF Viewer."""
    ohif_url: str
    study_instance_uid: str


class StudySnapshotCreate(BaseModel):
    """Solicitud para congelar un snapshot DICOM con hash SHA-256."""
    orthanc_study_id: str = Field(..., min_length=1, max_length=100)
    study_instance_uid: Optional[str] = Field(None, max_length=200)
    orthanc_series_id: Optional[str] = Field(None, max_length=100)
    orthanc_instance_id: Optional[str] = Field(None, max_length=100)
    id_estudio_dicom: Optional[uuid.UUID] = None
    etiqueta: Optional[str] = Field(None, max_length=200, examples=["CC Mama Derecha — Hallazgo principal"])
    notas: Optional[str] = Field(None, max_length=2000)
    metadatos_estudio: Optional[dict] = None
    imagen_base64: Optional[str] = Field(
        None,
        description="Imagen PNG/JPEG opcional en base64 (si no se envía, se intenta capturar desde Orthanc)",
    )
    mime_type: Optional[str] = Field("image/png", max_length=100)


class StudySnapshotResponse(BaseModel):
    """Respuesta de un snapshot (sin binario; usar /preview para ver la imagen)."""
    id: uuid.UUID
    id_consulta: uuid.UUID
    id_estudio_dicom: Optional[uuid.UUID] = None
    orthanc_study_id: str
    study_instance_uid: Optional[str] = None
    orthanc_series_id: Optional[str] = None
    orthanc_instance_id: Optional[str] = None
    etiqueta: Optional[str] = None
    notas: Optional[str] = None
    metadatos_estudio: Optional[dict] = None
    mime_type: str
    tamano_bytes: int
    tiene_imagen: bool = False
    checksum_sha256: str
    activo: bool
    created_at: datetime

    class Config:
        from_attributes = True
