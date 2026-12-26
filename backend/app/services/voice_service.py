# app/services/voice_service.py — Integración con whisper.cpp (whisper-server)
# Pipeline local CPU:
#   1. Convierte audio del navegador (WebM/Opus, MP4, OGG, WAV) a WAV PCM 16 kHz mono con ffmpeg.
#   2. Carga el glosario médico JSON de la especialidad activa (prompt inicial).
#   3. Envía a whisper-server (/inference) con temperature=0 y response_format=json.
#   4. Aplica normalización determinista (regex/diccionario) para estandarizar acrónimos clínicos.

import asyncio
import json
import logging
import os
import re
import subprocess
import tempfile
from pathlib import Path
from typing import Any, Dict, List, Optional

import httpx

from app.config import settings

logger = logging.getLogger(__name__)

GLOSARIOS_DIR = Path(__file__).resolve().parent.parent / "data" / "glosarios"

# Mapeo flexible desde nombres de especialidad o rutas hacia archivo de glosario
_MAPA_ESPECIALIDAD = {
    "mastologia": "mastologia",
    "mastología": "mastologia",
    "cirugia": "cirugia",
    "cirugía": "cirugia",
    "cirugia general": "cirugia",
    "cirugía general": "cirugia",
    "ginecologia": "ginecologia",
    "ginecología": "ginecologia",
    "ginecologia y obstetricia": "ginecologia",
    "ginecología y obstetricia": "ginecologia",
    "general": "general",
}

_GLOSARIO_CACHE: Dict[str, Dict[str, Any]] = {}


def _normalizar_clave_especialidad(especialidad: Optional[str]) -> str:
    if not especialidad:
        return "general"
    clave = especialidad.strip().lower()
    if clave in _MAPA_ESPECIALIDAD:
        return _MAPA_ESPECIALIDAD[clave]
    for k, v in _MAPA_ESPECIALIDAD.items():
        if k in clave:
            return v
    return "general"


def _cargar_glosario_archivo(nombre: str) -> Dict[str, Any]:
    if nombre in _GLOSARIO_CACHE:
        return _GLOSARIO_CACHE[nombre]
    ruta = GLOSARIOS_DIR / f"{nombre}.json"
    if not ruta.exists():
        logger.warning(f"⚠️ Glosario médico no encontrado: {ruta}")
        return {"especialidad": nombre, "prompt": "", "reemplazos": []}
    with ruta.open("r", encoding="utf-8") as f:
        data = json.load(f)
    _GLOSARIO_CACHE[nombre] = data
    return data


def obtener_contexto_especialidad(especialidad: Optional[str] = None) -> Dict[str, Any]:
    """Combina el glosario general con el específico de la especialidad."""
    clave = _normalizar_clave_especialidad(especialidad)
    general = _cargar_glosario_archivo("general")
    if clave == "general":
        return {
            "clave": "general",
            "prompt": general.get("prompt", ""),
            "reemplazos": list(general.get("reemplazos", [])),
        }

    especifico = _cargar_glosario_archivo(clave)
    prompt = " ".join(p for p in [especifico.get("prompt", ""), general.get("prompt", "")] if p).strip()
    # Limitar longitud del prompt para respetar el límite de ~224 tokens de Whisper
    prompt = prompt[:700]
    reemplazos = list(especifico.get("reemplazos", [])) + list(general.get("reemplazos", []))
    return {"clave": clave, "prompt": prompt, "reemplazos": reemplazos}


def _convertir_a_wav_16k_sync(audio_bytes: bytes, extension: str) -> bytes:
    """Convierte cualquier audio soportado por ffmpeg a WAV PCM s16le 16 kHz mono."""
    in_path = None
    out_path = None
    try:
        with tempfile.NamedTemporaryFile(suffix=f".{extension}", delete=False) as f_in:
            f_in.write(audio_bytes)
            in_path = f_in.name
        with tempfile.NamedTemporaryFile(suffix=".wav", delete=False) as f_out:
            out_path = f_out.name

        cmd = [
            "ffmpeg",
            "-y",
            "-loglevel", "error",
            "-i", in_path,
            "-vn",
            "-ac", "1",
            "-ar", "16000",
            "-c:a", "pcm_s16le",
            out_path,
        ]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
        if result.returncode != 0:
            raise RuntimeError(f"ffmpeg falló al convertir audio: {result.stderr.strip()}")

        with open(out_path, "rb") as f:
            return f.read()
    finally:
        for p in (in_path, out_path):
            if p and os.path.exists(p):
                try:
                    os.remove(p)
                except OSError:
                    pass


def _reemplazar_birads(match: re.Match) -> str:
    num = match.group(2)
    letra = (match.group(3) or "").upper()
    return f"BI-RADS {num}{letra}"


def normalizar_texto_medico(texto: str, reemplazos: List[Dict[str, Any]]) -> str:
    """Aplica normalizaciones deterministas de acrónimos y términos clínicos."""
    resultado = texto.strip()
    if not resultado:
        return resultado

    for regla in reemplazos:
        patron = regla.get("patron")
        if not patron:
            continue
        if regla.get("valor_fn") == "birads":
            resultado = re.sub(patron, _reemplazar_birads, resultado, flags=re.IGNORECASE)
        elif "valor" in regla:
            resultado = re.sub(patron, regla["valor"], resultado, flags=re.IGNORECASE)

    # Limpieza básica de espacios repetidos
    resultado = re.sub(r"[ \t]{2,}", " ", resultado).strip()
    return resultado


def _extension_desde_mime(mime_type: str) -> str:
    mime = (mime_type or "").lower()
    if "webm" in mime:
        return "webm"
    if "ogg" in mime:
        return "ogg"
    if "mp4" in mime or "m4a" in mime:
        return "mp4"
    if "mpeg" in mime or "mp3" in mime:
        return "mp3"
    return "wav"


async def transcribir_audio(
    audio_bytes: bytes,
    mime_type: str,
    especialidad: Optional[str] = None,
) -> Dict[str, Any]:
    """Convierte audio a WAV 16 kHz mono, invoca whisper-server (/inference) y normaliza texto."""
    ext = _extension_desde_mime(mime_type)

    # Convertir a WAV PCM 16 kHz mono fuera del event loop
    wav_bytes = await asyncio.to_thread(_convertir_a_wav_16k_sync, audio_bytes, ext)

    ctx = obtener_contexto_especialidad(especialidad)
    files = {"file": ("audio.wav", wav_bytes, "audio/wav")}
    data = {
        "response_format": "json",
        "language": "es",
        "temperature": "0.0",
        "temperature_inc": "0.2",
        "no_timestamps": "true",
    }
    if ctx["prompt"]:
        data["prompt"] = ctx["prompt"]

    async with httpx.AsyncClient(timeout=settings.WHISPER_TIMEOUT) as client:
        try:
            response = await client.post(settings.WHISPER_URL, data=data, files=files)
            response.raise_for_status()
        except httpx.HTTPError as exc:
            logger.error(f"❌ Error al llamar a whisper-server ({settings.WHISPER_URL}): {exc}")
            raise

    payload = response.json()
    texto_crudo = (payload.get("text") or "").strip()
    texto_limpio = normalizar_texto_medico(texto_crudo, ctx["reemplazos"])

    return {
        "text": texto_limpio,
        "segments": payload.get("segments", []),
        "language": payload.get("language", "es"),
        "especialidad": ctx["clave"],
    }


async def extraer_datos_clinicos(texto: str, especialidad: str) -> Dict[str, Any]:
    """Extracción de campos estructurados a partir del texto.
    Implementación MVP conservada (Opción 3). Futuro: aplicar regex o LLM local.
    """
    return {}
