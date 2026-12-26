# ═══════════════════════════════════════════════════════════
# app/schemas/auth.py — Schemas Pydantic de Autenticación
# ═══════════════════════════════════════════════════════════
from pydantic import BaseModel, EmailStr, Field, field_validator
from typing import Optional, Literal
from uuid import UUID
from datetime import datetime
import re


# ── Entrada: Login ────────────────────────────────────────────
class LoginRequest(BaseModel):
    """Credenciales de inicio de sesión."""
    correo: EmailStr = Field(description="Correo institucional del usuario")
    password: str = Field(
        min_length=8, max_length=100,
        description="Contraseña del usuario"
    )

    model_config = {"json_schema_extra": {
        "example": {
            "correo": "dr.garcia@hce-medpro.local",
            "password": "MiPassword123!"
        }
    }}


# ── Salida: Tokens de acceso ──────────────────────────────────
class TokenResponse(BaseModel):
    """Respuesta exitosa de autenticación."""
    access_token: str
    refresh_token: str
    token_type: str = "Bearer"
    expires_in: int = Field(description="Segundos hasta expiración del access token")
    usuario: "UsuarioTokenInfo"


class UsuarioTokenInfo(BaseModel):
    """Información básica del usuario incluida en la respuesta de login."""
    id: UUID
    nombres: str
    apellidos: str
    correo: str
    rol: Literal[
        "ARQUITECTO_SISTEMA",
        "MEDICO_MASTOLOGIA",
        "MEDICO_CIRUGIA",
        "MEDICO_GINECO_OBSTETRICIA",
        "ENFERMERIA",
        "LECTURA",
    ]
    especialidad: Optional[str] = None

    model_config = {"from_attributes": True}


# Necesario para la referencia forward en TokenResponse
TokenResponse.model_rebuild()


# ── Entrada: Refresh ──────────────────────────────────────────
class RefreshRequest(BaseModel):
    """Petición para renovar el access token usando el refresh token."""
    refresh_token: str = Field(min_length=10)


# ── Entrada: Cambio de contraseña ─────────────────────────────
class CambiarPasswordRequest(BaseModel):
    """Datos para cambio de contraseña autenticado."""
    password_actual: str = Field(min_length=8, max_length=100)
    password_nuevo: str = Field(min_length=10, max_length=100)
    password_confirmacion: str = Field(min_length=10, max_length=100)

    @field_validator("password_nuevo")
    @classmethod
    def validar_fortaleza_password(cls, v: str) -> str:
        """
        Contraseña médica debe ser robusta:
        - Mínimo 10 caracteres
        - Al menos 1 mayúscula
        - Al menos 1 número
        - Al menos 1 carácter especial
        """
        if len(v) < 10:
            raise ValueError("La nueva contraseña debe tener al menos 10 caracteres")
        if not re.search(r"[A-Z]", v):
            raise ValueError("Debe contener al menos una letra mayúscula")
        if not re.search(r"\d", v):
            raise ValueError("Debe contener al menos un número")
        if not re.search(r"[!@#$%^&*(),.?\":{}|<>\-_+]", v):
            raise ValueError("Debe contener al menos un carácter especial")
        return v

    @field_validator("password_confirmacion")
    @classmethod
    def validar_confirmacion(cls, v: str, info) -> str:
        if "password_nuevo" in info.data and v != info.data["password_nuevo"]:
            raise ValueError("Las contraseñas no coinciden")
        return v


# ── Schemas de Administración de Usuarios ────────────────────
class UsuarioCreate(BaseModel):
    """Schema para crear un nuevo usuario (solo ARQUITECTO_SISTEMA)."""
    cedula: str = Field(min_length=4, max_length=25)
    correo: EmailStr
    nombres: str = Field(min_length=2, max_length=100)
    apellidos: str = Field(min_length=2, max_length=100)
    especialidad: Optional[str] = Field(None, max_length=150)
    registro_medico: Optional[str] = Field(None, max_length=50)
    rol: Literal[
        "ARQUITECTO_SISTEMA",
        "MEDICO_MASTOLOGIA",
        "MEDICO_CIRUGIA",
        "MEDICO_GINECO_OBSTETRICIA",
        "ENFERMERIA",
        "LECTURA",
    ]
    password: str = Field(min_length=10, max_length=100)

    @field_validator("cedula")
    @classmethod
    def validar_cedula(cls, v: str) -> str:
        v = v.strip().upper()
        if not re.match(r"^[A-Z0-9\-\.]+$", v):
            raise ValueError("La cédula solo puede contener letras, números, guiones o puntos")
        return v

    @field_validator("nombres", "apellidos")
    @classmethod
    def validar_nombre(cls, v: str) -> str:
        v = v.strip()
        if not re.match(r"^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s\-']+$", v):
            raise ValueError("Solo puede contener letras y caracteres válidos")
        return v.title()


class UsuarioResponse(BaseModel):
    """Respuesta completa de un usuario (sin datos sensibles)."""
    id: UUID
    cedula: str
    correo: str
    nombres: str
    apellidos: str
    especialidad: Optional[str]
    registro_medico: Optional[str]
    rol: str
    activo: bool
    bloqueado: bool
    intentos_fallidos: int
    ultimo_login: Optional[datetime]
    created_at: datetime

    model_config = {"from_attributes": True}


class UsuarioUpdate(BaseModel):
    """Actualización parcial de usuario (solo campos permitidos)."""
    nombres: Optional[str] = Field(None, min_length=2, max_length=100)
    apellidos: Optional[str] = Field(None, min_length=2, max_length=100)
    especialidad: Optional[str] = Field(None, max_length=150)
    registro_medico: Optional[str] = Field(None, max_length=50)
    rol: Optional[Literal[
        "ARQUITECTO_SISTEMA",
        "MEDICO_MASTOLOGIA",
        "MEDICO_CIRUGIA",
        "MEDICO_GINECO_OBSTETRICIA",
        "ENFERMERIA",
        "LECTURA",
    ]] = None

    model_config = {"from_attributes": True}


# ── Respuesta de mensajes simples ─────────────────────────────
class MensajeResponse(BaseModel):
    mensaje: str
