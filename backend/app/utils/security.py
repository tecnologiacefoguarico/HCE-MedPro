# ═══════════════════════════════════════════════════════════
# app/utils/security.py — JWT, bcrypt, cifrado y dependencias
# Utilidades de seguridad para HCE-MedPro
# ═══════════════════════════════════════════════════════════
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet
from fastapi import Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
import secrets
import logging

from app.config import settings
from app.database import get_db

logger = logging.getLogger(__name__)
pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)
security = HTTPBearer()
# Variante opcional de HTTPBearer: NO falla si no hay header Authorization.
# Permite que `get_current_user_from_request` lea el token desde `?token=`
# (necesario para `<img src="...?token=">` que no puede inyectar headers HTTP).
security_optional = HTTPBearer(auto_error=False)
fernet = Fernet(settings.ENCRYPTION_KEY)


# ── Contraseñas ───────────────────────────────────────────────
def hash_password(plain: str) -> str:
    """Hash bcrypt con factor 12 (mínimo para sistemas médicos)."""
    return pwd_context.hash(plain)


def verify_password(plain: str, hashed: str) -> bool:
    """Verificación en tiempo constante — previene timing attacks."""
    return pwd_context.verify(plain, hashed)


# ── JWT ───────────────────────────────────────────────────────
def create_access_token(data: dict, expires_minutes: Optional[int] = None) -> str:
    """
    Crea token JWT de acceso.
    Incluye JTI (JWT ID) para soporte de revocación futura.
    """
    payload = data.copy()
    expire = datetime.now(timezone.utc) + timedelta(
        minutes=expires_minutes or settings.ACCESS_TOKEN_EXPIRE_MINUTES
    )
    payload.update({
        "exp": expire,
        "iat": datetime.now(timezone.utc),
        "type": "access",
        "jti": secrets.token_hex(16),
    })
    return jwt.encode(payload, settings.SECRET_KEY, algorithm=settings.ALGORITHM)


def create_refresh_token(user_id: str) -> tuple[str, str]:
    """
    Crea refresh token de 30 días.
    Retorna (token_plain, token_hash).
    Solo guardar el HASH en la base de datos.
    """
    token = secrets.token_urlsafe(64)
    return token, pwd_context.hash(token)


def decode_token(token: str) -> dict:
    """Decodifica y valida un JWT."""
    try:
        payload = jwt.decode(token, settings.SECRET_KEY, algorithms=[settings.ALGORITHM])
        if payload.get("type") != "access":
            raise JWTError("Tipo de token inválido")
        return payload
    except JWTError as e:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token inválido o expirado",
            headers={"WWW-Authenticate": "Bearer"},
        ) from e


# ── Cifrado datos sensibles ───────────────────────────────────
def encrypt_data(data: str) -> str:
    """AES-256 (Fernet) para datos especialmente sensibles."""
    return fernet.encrypt(data.encode()).decode()


def decrypt_data(encrypted: str) -> str:
    return fernet.decrypt(encrypted.encode()).decode()


# ── Dependencia de autenticación ─────────────────────────────
async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(security),
    db: AsyncSession = Depends(get_db),
):
    """
    Dependencia FastAPI para endpoints autenticados.
    Uso: usuario = Depends(get_current_user)
    """
    payload = decode_token(credentials.credentials)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token sin identidad de usuario")

    from app.models.usuario import Usuario
    from sqlalchemy import select
    result = await db.execute(select(Usuario).where(
        Usuario.id == user_id,
        Usuario.activo == True
    ))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(status_code=401, detail="Usuario no encontrado o inactivo")

    return usuario


def require_roles(*roles: str):
    """
    Dependencia de autorización por rol.
    Uso: Depends(require_roles("ARQUITECTO_SISTEMA", "MEDICO_MASTOLOGIA"))
    """
    async def _check(usuario=Depends(get_current_user)):
        if usuario.rol not in roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Acceso denegado. Se requiere uno de los roles: {', '.join(roles)}"
            )
        return usuario
    return _check


# ── Autenticación con token por header O query string ─────────
async def get_current_user_from_request(
    request: Request,
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(security_optional),
    db: AsyncSession = Depends(get_db),
):
    """
    Dependencia que acepta JWT desde el header `Authorization: Bearer xxx`
    o desde el query param `?token=xxx`. Necesario para recursos consumidos
    por etiquetas HTML (`<img src>`, `<iframe src>`) que no pueden inyectar
    headers HTTP. Se usa en endpoints de descarga/preview de adjuntos.
    """
    token: Optional[str] = None
    if credentials and credentials.credentials:
        token = credentials.credentials
    if not token:
        token = request.query_params.get("token")
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Token no proporcionado (header o query).",
            headers={"WWW-Authenticate": "Bearer"},
        )

    payload = decode_token(token)
    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Token sin identidad de usuario")

    from app.models.usuario import Usuario
    result = await db.execute(select(Usuario).where(
        Usuario.id == user_id,
        Usuario.activo == True,
    ))
    usuario = result.scalar_one_or_none()

    if not usuario:
        raise HTTPException(status_code=401, detail="Usuario no encontrado o inactivo")

    return usuario


# ── Helpers de generación segura ─────────────────────────────
def generate_secret_key() -> str:
    """Genera una SECRET_KEY segura para el .env"""
    return secrets.token_hex(64)


def generate_fernet_key() -> str:
    """Genera una ENCRYPTION_KEY Fernet para el .env"""
    return Fernet.generate_key().decode()
