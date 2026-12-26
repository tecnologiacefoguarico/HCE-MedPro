# ═══════════════════════════════════════════════════════════
# HCE-MedPro Backend — FastAPI Application Entry Point
# Sistema de Historia Clínica Electrónica
# Mastología & Cirugía General
# ═══════════════════════════════════════════════════════════

from contextlib import asynccontextmanager
from fastapi import FastAPI, Request, status
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from fastapi.responses import JSONResponse
from fastapi.exceptions import RequestValidationError

from app.config import settings
from app.database import init_db
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.routers import (
    auth,
    pacientes,
    consultas_mastologia,
    consultas_cirugia,
    consultas_ginecologia,
    adjuntos,
    pacs,
    reportes,
    admin,
    voice,
)
import logging

# ── Logging configurado en español ──────────────────────────
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
    datefmt="%Y-%m-%d %H:%M:%S",
)
logger = logging.getLogger("hce_medpro")


# ── Lifecycle: inicio y cierre de la aplicación ─────────────
@asynccontextmanager
async def lifespan(app: FastAPI):
    logger.info("══════════════════════════════════════════")
    logger.info("  HCE-MedPro Backend iniciando...")
    logger.info(f"  Entorno: {settings.ENVIRONMENT}")
    logger.info(f"  Versión: {settings.APP_VERSION}")
    logger.info("══════════════════════════════════════════")
    await init_db()
    yield
    logger.info("HCE-MedPro Backend detenido correctamente.")


# ── Instancia FastAPI ────────────────────────────────────────
app = FastAPI(
    title="HCE-MedPro API",
    description="""
    ## Sistema de Historia Clínica Electrónica
    
    API REST para el manejo de expedientes clínicos especializados en:
    - **Mastología**: BI-RADS, TNM, inmunohistoquímica, mastograma
    - **Cirugía General**: Riesgo quirúrgico ASA, Charlson, exploración abdominal
    - **PACS**: Gestión de imágenes DICOM vía Orthanc
    - **Informes**: Generación automática de reportes médicos
    
    Todos los endpoints requieren autenticación JWT excepto `/health`.
    """,
    version=settings.APP_VERSION,
    docs_url="/docs" if settings.DEBUG else None,
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None,
    lifespan=lifespan,
)


# ── Middlewares ──────────────────────────────────────────────

# Headers de seguridad HTTP
app.add_middleware(SecurityHeadersMiddleware)

# CORS — Solo orígenes autorizados
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token", "Accept"],
    expose_headers=["X-Total-Count", "X-Page", "X-Per-Page"],
)

# Hosts de confianza
if settings.ALLOWED_HOSTS:
    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=settings.ALLOWED_HOSTS,
    )


# ── Manejo de errores global ─────────────────────────────────

@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    """Errores de validación Pydantic en español."""
    errores = []
    for error in exc.errors():
        campo = " → ".join(str(loc) for loc in error["loc"] if loc != "body")
        errores.append({
            "campo": campo,
            "mensaje": _traducir_error_validacion(error["msg"]),
            "tipo": error["type"]
        })
    return JSONResponse(
        status_code=status.HTTP_422_UNPROCESSABLE_ENTITY,
        content={"detalle": "Error de validación en los datos enviados", "errores": errores}
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Error interno no controlado — log completo, respuesta segura."""
    logger.error(f"Error no controlado en {request.url}: {exc}", exc_info=True)
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detalle": "Error interno del servidor. Por favor contacte al administrador."}
    )


def _traducir_error_validacion(msg: str) -> str:
    traducciones = {
        "field required": "Campo obligatorio",
        "value is not a valid email": "Correo electrónico inválido",
        "ensure this value has at least": "El valor debe tener al menos",
        "ensure this value has at most": "El valor no puede superar",
        "value is not a valid integer": "Debe ser un número entero",
        "value is not a valid date": "Fecha inválida (use formato YYYY-MM-DD)",
    }
    for en, es in traducciones.items():
        if en in msg.lower():
            return msg.replace(en, es)
    return msg


# ── Endpoints base ───────────────────────────────────────────

@app.get("/health", tags=["Sistema"], summary="Estado del sistema")
async def health_check():
    """Verificación de salud del sistema. No requiere autenticación."""
    return {
        "status": "operativo",
        "sistema": "HCE-MedPro",
        "version": settings.APP_VERSION,
        "entorno": settings.ENVIRONMENT,
    }


@app.get("/", tags=["Sistema"], include_in_schema=False)
async def root():
    return {"mensaje": "HCE-MedPro API — Mastología & Cirugía General"}


# ── Registro de routers ──────────────────────────────────────
PREFIX = "/api/v1"

app.include_router(auth.router,                    prefix=PREFIX)
app.include_router(pacientes.router,               prefix=PREFIX)
app.include_router(consultas_mastologia.router,    prefix=PREFIX)
app.include_router(consultas_cirugia.router,       prefix=PREFIX)
app.include_router(consultas_ginecologia.router,   prefix=PREFIX)
app.include_router(adjuntos.router,                 prefix=PREFIX)
app.include_router(pacs.router,                    prefix=PREFIX)
app.include_router(reportes.router,                prefix=PREFIX)
app.include_router(admin.router,                   prefix=PREFIX)
app.include_router(voice.router,                   prefix=PREFIX)
