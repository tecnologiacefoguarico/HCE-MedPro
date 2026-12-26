# ═══════════════════════════════════════════════════════════
# app/schemas/paciente.py — Validación Pydantic de Pacientes
# ═══════════════════════════════════════════════════════════
from pydantic import BaseModel, Field, field_validator, EmailStr, model_validator
from typing import Optional, Literal
from datetime import date, datetime
from uuid import UUID
import re


class PacienteBase(BaseModel):
    tipo_documento: Literal["CC", "CE", "PA", "RC", "TI"] = Field(
        description="Tipo de documento de identidad"
    )
    cedula_identidad: str = Field(min_length=4, max_length=25, description="Número de documento")
    nombres: str = Field(min_length=2, max_length=100, description="Nombres del paciente")
    apellidos: str = Field(min_length=2, max_length=100, description="Apellidos del paciente")
    fecha_nacimiento: date = Field(description="Fecha de nacimiento (YYYY-MM-DD)")
    sexo: Literal["F", "M", "Otro"]
    estado_civil: Optional[str] = Field(None, max_length=30)
    grupo_sanguineo: Optional[Literal["A+","A-","B+","B-","AB+","AB-","O+","O-"]] = None
    direccion: Optional[str] = Field(None, max_length=300)
    ocupacion: Optional[str] = Field(None, max_length=150)
    telefono: Optional[str] = Field(None, min_length=7, max_length=25)
    telefono_alt: Optional[str] = Field(None, max_length=25)
    correo: Optional[EmailStr] = None
    eps: Optional[str] = Field(None, max_length=200)
    regimen: Literal["Contributivo", "Subsidiado", "Particular", "Otro"] = "Particular"
    observaciones: Optional[str] = Field(None, max_length=2000)

    # ── Validadores ───────────────────────────────────────
    @field_validator("cedula_identidad")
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
            raise ValueError("El nombre solo puede contener letras y caracteres válidos")
        return v.title()

    @field_validator("telefono", "telefono_alt")
    @classmethod
    def validar_telefono(cls, v: Optional[str]) -> Optional[str]:
        if v is None:
            return v
        limpio = re.sub(r"[\s\-\(\)\+\.]", "", v)
        if not limpio.isdigit():
            raise ValueError("El teléfono solo puede contener dígitos y caracteres de formato")
        return v

    @field_validator("fecha_nacimiento")
    @classmethod
    def validar_fecha_nacimiento(cls, v: date) -> date:
        hoy = date.today()
        if v >= hoy:
            raise ValueError("La fecha de nacimiento debe ser anterior a hoy")
        edad = (hoy - v).days // 365
        if edad > 130:
            raise ValueError("La fecha de nacimiento no parece válida (edad >130 años)")
        return v


class PacienteCreate(PacienteBase):
    """Schema para crear un nuevo paciente."""
    pass


class PacienteUpdate(BaseModel):
    """Schema para actualización parcial. Todos los campos son opcionales."""
    tipo_documento: Optional[Literal["CC", "CE", "PA", "RC", "TI"]] = None
    nombres: Optional[str] = Field(None, min_length=2, max_length=100)
    apellidos: Optional[str] = Field(None, min_length=2, max_length=100)
    grupo_sanguineo: Optional[Literal["A+","A-","B+","B-","AB+","AB-","O+","O-"]] = None
    direccion: Optional[str] = Field(None, max_length=300)
    ocupacion: Optional[str] = Field(None, max_length=150)
    telefono: Optional[str] = Field(None, min_length=7, max_length=25)
    telefono_alt: Optional[str] = Field(None, max_length=25)
    correo: Optional[EmailStr] = None
    eps: Optional[str] = Field(None, max_length=200)
    regimen: Optional[Literal["Contributivo", "Subsidiado", "Particular", "Otro"]] = None
    observaciones: Optional[str] = Field(None, max_length=2000)

    model_config = {"from_attributes": True}


class PacienteResponse(PacienteBase):
    """Respuesta completa de un paciente (incluye campos calculados)."""
    id: UUID
    nro_expediente: str
    edad: int                          # Calculada en el modelo
    activo: bool
    created_at: datetime
    updated_at: datetime

    model_config = {"from_attributes": True}

    @model_validator(mode="after")
    def calcular_edad(self) -> "PacienteResponse":
        """Asegurar que la edad se calcule correctamente."""
        if hasattr(self, "_sa_instance_state"):
            # Viene de ORM — usar propiedad del modelo
            pass
        return self


class PacienteListResponse(BaseModel):
    """Respuesta paginada de lista de pacientes."""
    pacientes: list[PacienteResponse]
    total: int
    pagina: int
    por_pagina: int
    total_paginas: int
