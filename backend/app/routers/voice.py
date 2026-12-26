# app/routers/voice.py — Router para el subsistema de voz (dictado y extracción)

from typing import Optional
from fastapi import APIRouter, Depends, HTTPException, Request, UploadFile, File, Form, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.utils.security import get_current_user
from app.services.voice_service import transcribir_audio, extraer_datos_clinicos
from app.schemas.voice import VoiceTranscribeResponse, VoiceExtractRequest, VoiceExtractResponse
from app.models.audit_log import AccionAudit
from app.services.audit_service import registrar_evento
from app.config import settings

router = APIRouter(prefix="/voice", tags=["Voz/Transcripción"])

@router.post(
    "/transcribir",
    response_model=VoiceTranscribeResponse,
    status_code=status.HTTP_200_OK,
    summary="Transcribe audio (via whisper.cpp) con glosario médico y devuelve texto",
)
async def transcribir(
    request: Request,
    file: UploadFile = File(..., description="Archivo de audio (webm, wav, mp3, ogg, etc.)"),
    especialidad: Optional[str] = Form(None, description="Especialidad clínica para glosario médico"),
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
) -> VoiceTranscribeResponse:
    mime = (file.content_type or "").lower()
    if not mime.startswith("audio/"):
        raise HTTPException(
            status_code=status.HTTP_415_UNSUPPORTED_MEDIA_TYPE,
            detail=f"Tipo MIME no soportado para dictado de voz: '{mime}'",
        )
    contenido = await file.read()
    if not contenido:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="El archivo de audio está vacío.",
        )
    try:
        resultado = await transcribir_audio(contenido, mime, especialidad=especialidad)
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"El servicio de transcripción de voz no está disponible: {str(exc)}",
        )
    if getattr(settings, "VOZ_AUDIT_LOG", False):
        await registrar_evento(
            db=db,
            accion=AccionAudit.DICTADO_TRANSCRITO,
            recurso="consulta",
            usuario=usuario,
            request=request,
            metadatos={
                "modo": "whisper_cpp",
                "modelo": getattr(settings, "WHISPER_MODEL", "small-q5_1"),
                "especialidad": resultado.get("especialidad", especialidad or "general"),
                "tamano_bytes": len(contenido),
                "idioma": resultado.get("language"),
            },
        )
    return VoiceTranscribeResponse(
        texto=resultado.get("text", "").strip(),
        segmentos=resultado.get("segments", []),
        idioma=resultado.get("language"),
    )

@router.post(
    "/extraer",
    response_model=VoiceExtractResponse,
    status_code=status.HTTP_200_OK,
    summary="Extrae datos estructurados de texto transcrito",
)
async def extraer(
    payload: VoiceExtractRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user),
) -> VoiceExtractResponse:
    campos = await extraer_datos_clinicos(payload.texto, payload.especialidad)
    if getattr(settings, "VOZ_AUDIT_LOG", False):
        await registrar_evento(
            db=db,
            accion=AccionAudit.DICTADO_TRANSCRITO,
            recurso="consulta",
            usuario=usuario,
            request=request,
            metadatos={
                "modo": "extraction",
                "especialidad": payload.especialidad,
                "tamano_bytes": len(payload.texto.encode()),
            },
        )
    return VoiceExtractResponse(campos_extraidos=campos)
