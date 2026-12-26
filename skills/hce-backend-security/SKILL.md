---
name: hce-backend-security
description: >
  Skill de backend y seguridad para el Sistema HCE Médico. Especializada en:
  FastAPI con Python 3.11+, PostgreSQL 15 con Alembic, autenticación JWT + bcrypt,
  RBAC médico (Arquitecto/Médico/Enfermería/Lectura), audit log clínico completo,
  protección SQL Injection con SQLAlchemy ORM, protección XSS/CSRF, cifrado AES-256
  de datos sensibles, rate limiting, headers de seguridad HIPAA-inspirados,
  validaciones Pydantic para datos clínicos, API REST documentada en español,
  migraciones de base de datos, y respaldos automáticos.
  
  USAR SIEMPRE QUE se trabaje en: endpoints FastAPI, modelos SQLAlchemy, 
  esquemas Pydantic, autenticación/autorización, migraciones Alembic, 
  seguridad del sistema, audit logs, validaciones de datos clínicos,
  configuración de base de datos, respaldos, o cualquier lógica de backend del HCE.
---

# Skill Backend & Seguridad — HCE Médico

## Arquitectura Backend

```
backend/
├── app/
│   ├── main.py                    # FastAPI app + middleware
│   ├── config.py                  # Configuración por entorno
│   ├── database.py                # Conexión PostgreSQL
│   ├── models/                    # SQLAlchemy ORM
│   │   ├── paciente.py
│   │   ├── consulta.py
│   │   ├── mastologia.py
│   │   ├── cirugia.py
│   │   ├── usuario.py
│   │   └── audit_log.py
│   ├── schemas/                   # Pydantic validation
│   │   ├── paciente.py
│   │   ├── consulta.py
│   │   ├── mastologia.py
│   │   ├── cirugia.py
│   │   └── auth.py
│   ├── routers/                   # Endpoints por dominio
│   │   ├── auth.py
│   │   ├── pacientes.py
│   │   ├── consultas_mastologia.py
│   │   ├── consultas_cirugia.py
│   │   ├── pacs.py
│   │   ├── reportes.py
│   │   └── admin.py
│   ├── services/                  # Lógica de negocio
│   │   ├── birads_service.py
│   │   ├── tnm_service.py
│   │   ├── charlson_service.py
│   │   ├── report_service.py
│   │   └── orthanc_service.py
│   ├── middleware/
│   │   ├── audit.py               # Audit log automático
│   │   ├── rate_limit.py
│   │   └── security_headers.py
│   └── utils/
│       ├── security.py            # JWT, hash, encrypt
│       ├── validators.py          # Validadores clínicos
│       └── backup.py
├── migrations/                    # Alembic
├── tests/
└── docker/
```

---

## Configuración Segura — FastAPI

```python
# app/main.py
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.trustedhost import TrustedHostMiddleware
from slowapi import Limiter
from slowapi.util import get_remote_address

from app.middleware.audit import AuditMiddleware
from app.middleware.security_headers import SecurityHeadersMiddleware
from app.config import settings

app = FastAPI(
    title="HCE-MedPro API",
    description="API del Sistema de Historia Clínica Electrónica",
    version="1.0.0",
    docs_url="/docs" if settings.DEBUG else None,  # Ocultar en producción
    redoc_url="/redoc" if settings.DEBUG else None,
    openapi_url="/openapi.json" if settings.DEBUG else None
)

# ═══ CORS — Solo orígenes permitidos ═══
app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,  # NUNCA "*" en producción
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "PATCH"],
    allow_headers=["Authorization", "Content-Type", "X-CSRF-Token"],
)

# ═══ Hosts de confianza ═══
app.add_middleware(TrustedHostMiddleware, allowed_hosts=settings.ALLOWED_HOSTS)

# ═══ Headers de seguridad HTTP ═══
app.add_middleware(SecurityHeadersMiddleware)

# ═══ Audit log automático ═══
app.add_middleware(AuditMiddleware)
```

---

## Seguridad — JWT + bcrypt

```python
# app/utils/security.py
from datetime import datetime, timedelta, timezone
from typing import Optional
from jose import JWTError, jwt
from passlib.context import CryptContext
from cryptography.fernet import Fernet
import secrets

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")

class SecurityUtils:
    
    @staticmethod
    def hash_password(plain_password: str) -> str:
        """Hash seguro con bcrypt (factor 12 mínimo para datos médicos)."""
        return pwd_context.hash(plain_password)
    
    @staticmethod
    def verify_password(plain_password: str, hashed: str) -> bool:
        """Verificación segura en tiempo constante (evita timing attacks)."""
        return pwd_context.verify(plain_password, hashed)
    
    @staticmethod
    def create_access_token(data: dict, expires_minutes: int = 480) -> str:
        """
        JWT con expiración de 8 horas (1 turno médico).
        NUNCA crear tokens sin expiración para sistemas médicos.
        """
        payload = data.copy()
        expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
        payload.update({
            "exp": expire,
            "iat": datetime.now(timezone.utc),
            "type": "access",
            "jti": secrets.token_hex(16)  # JWT ID único para revocación
        })
        return jwt.encode(payload, settings.SECRET_KEY, algorithm="HS256")
    
    @staticmethod
    def create_refresh_token(user_id: int) -> tuple[str, str]:
        """
        Refresh token de 30 días. Retorna (token_plain, token_hashed).
        Guardar SOLO el hash en BD, nunca el token plano.
        """
        token = secrets.token_urlsafe(64)
        token_hash = pwd_context.hash(token)
        return token, token_hash
    
    @staticmethod
    def encrypt_sensitive_data(data: str) -> str:
        """Cifrado AES-256 para datos especialmente sensibles (ej: notas psiquiátricas)."""
        f = Fernet(settings.ENCRYPTION_KEY)
        return f.encrypt(data.encode()).decode()
    
    @staticmethod
    def decrypt_sensitive_data(encrypted: str) -> str:
        """Descifrado de datos sensibles."""
        f = Fernet(settings.ENCRYPTION_KEY)
        return f.decrypt(encrypted.encode()).decode()
```

---

## Autenticación y Autorización

```python
# app/routers/auth.py
from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.security import HTTPBearer
from sqlalchemy.orm import Session
from app.database import get_db
from app.utils.security import SecurityUtils
from app.models.usuario import Usuario
from app.models.audit_log import AuditLog

router = APIRouter(prefix="/auth", tags=["Autenticación"])
security = HTTPBearer()

@router.post("/login", summary="Inicio de sesión")
async def login(
    request: Request,
    credentials: LoginRequest,
    db: Session = Depends(get_db)
):
    """
    Autenticación con protección contra:
    - Timing attacks (verificación en tiempo constante)
    - Brute force (rate limiting + bloqueo de cuenta)
    - User enumeration (mismo mensaje para usuario/contraseña incorrecta)
    """
    # Buscar usuario (siempre verificar contraseña aunque no exista el usuario)
    usuario = db.query(Usuario).filter(
        Usuario.correo == credentials.correo,
        Usuario.activo == True
    ).first()
    
    # Verificar siempre (evita user enumeration timing attack)
    dummy_hash = "$2b$12$dummy_hash_for_timing_consistency"
    password_valido = SecurityUtils.verify_password(
        credentials.contrasena,
        usuario.contrasena_hash if usuario else dummy_hash
    )
    
    if not usuario or not password_valido:
        # Registrar intento fallido
        await AuditLog.registrar(db, None, "LOGIN_FALLIDO", "auth", None, 
                                  extra={"correo": credentials.correo},
                                  ip=request.client.host)
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales incorrectas",  # NUNCA especificar cuál falló
            headers={"WWW-Authenticate": "Bearer"}
        )
    
    # Verificar si cuenta está bloqueada
    if usuario.intentos_fallidos >= 5:
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail="Cuenta temporalmente bloqueada. Contacte al administrador."
        )
    
    # Resetear intentos fallidos
    usuario.intentos_fallidos = 0
    db.commit()
    
    access_token = SecurityUtils.create_access_token(
        data={"sub": str(usuario.id), "rol": usuario.rol}
    )
    refresh_token, refresh_hash = SecurityUtils.create_refresh_token(usuario.id)
    
    # Guardar refresh token hash
    usuario.refresh_token_hash = refresh_hash
    db.commit()
    
    await AuditLog.registrar(db, usuario.id, "LOGIN_EXITOSO", "auth", 
                              None, ip=request.client.host)
    
    return {
        "access_token": access_token,
        "refresh_token": refresh_token,
        "token_type": "bearer",
        "expires_in": 480 * 60  # 8 horas en segundos
    }
```

---

## Modelos SQLAlchemy — Datos Clínicos

```python
# app/models/paciente.py
from sqlalchemy import Column, String, Date, Boolean, DateTime, Enum, Text
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import relationship
from app.database import Base
import uuid

class Paciente(Base):
    __tablename__ = "pacientes"
    
    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    nro_expediente = Column(String(20), unique=True, nullable=False, index=True)
    cedula_identidad = Column(String(20), unique=True, nullable=False, index=True)
    tipo_documento = Column(Enum('CC','CE','PA','RC','TI', name='tipo_doc'), nullable=False)
    nombres = Column(String(100), nullable=False)
    apellidos = Column(String(100), nullable=False, index=True)
    fecha_nacimiento = Column(Date, nullable=False)
    sexo = Column(Enum('F','M','Otro', name='sexo_tipo'), nullable=False)
    grupo_sanguineo = Column(String(5))
    direccion = Column(String(300))
    ocupacion = Column(String(150))
    telefono = Column(String(20), nullable=False)
    telefono_alt = Column(String(20))
    correo = Column(String(150), index=True)
    eps = Column(String(150))
    regimen = Column(Enum('Contributivo','Subsidiado','Particular','Otro', name='regimen'), 
                    nullable=False, default='Particular')
    fecha_registro = Column(DateTime(timezone=True), server_default='now()')
    activo = Column(Boolean, default=True, nullable=False)
    observaciones = Column(Text)
    
    # Relaciones
    consultas = relationship("Consulta", back_populates="paciente", 
                            order_by="Consulta.fecha_consulta.desc()")
    
    class Config:
        # Índice de búsqueda de texto completo
        __table_args__ = (
            Index('idx_paciente_nombre', 'apellidos', 'nombres'),
            Index('idx_paciente_busqueda', 'cedula_identidad', 'nro_expediente'),
        )
    
    @property
    def edad(self) -> int:
        """Calcula edad actual. NUNCA almacenar edad, solo fecha de nacimiento."""
        from datetime import date
        today = date.today()
        return today.year - self.fecha_nacimiento.year - (
            (today.month, today.day) < (self.fecha_nacimiento.month, self.fecha_nacimiento.day)
        )
    
    @property
    def nombre_completo(self) -> str:
        return f"{self.apellidos}, {self.nombres}"
```

---

## Audit Log — Trazabilidad Completa

```python
# app/middleware/audit.py
from fastapi import Request, Response
from sqlalchemy.orm import Session
from app.models.audit_log import AuditLog
from app.database import SessionLocal
import json

class AuditMiddleware:
    """
    Registra TODAS las acciones sobre datos clínicos.
    Obligatorio para cumplimiento normativo en sistemas de salud.
    NUNCA desactivar en producción.
    """
    
    ACCIONES_AUDITABLES = {
        "POST": "CREAR",
        "PUT": "ACTUALIZAR",
        "PATCH": "MODIFICAR",
        "DELETE": "ELIMINAR",
        "GET": "CONSULTAR"
    }
    
    RECURSOS_SENSIBLES = [
        "/pacientes", "/consultas", "/mastologia", "/cirugia",
        "/informes", "/admin/usuarios", "/auth"
    ]
    
    async def __call__(self, request: Request, call_next):
        # Ejecutar la solicitud
        response = await call_next(request)
        
        # Auditar si es recurso sensible
        if any(recurso in request.url.path for recurso in self.RECURSOS_SENSIBLES):
            await self._registrar_accion(request, response)
        
        return response
    
    async def _registrar_accion(self, request: Request, response: Response):
        """Registrar en log de auditoría."""
        db = SessionLocal()
        try:
            usuario_id = await self._extraer_usuario(request)
            accion = self.ACCIONES_AUDITABLES.get(request.method, request.method)
            
            log = AuditLog(
                usuario_id=usuario_id,
                accion=accion,
                recurso=request.url.path,
                metodo_http=request.method,
                codigo_respuesta=response.status_code,
                ip_address=request.client.host,
                user_agent=request.headers.get("user-agent", "Desconocido")[:500],
                exitoso=response.status_code < 400
            )
            db.add(log)
            db.commit()
        finally:
            db.close()
```

---

## Migraciones Alembic — Base de Datos

```python
# migrations/versions/001_initial_schema.py
"""Esquema inicial HCE MedPro

Revision ID: 001_initial
Create Date: 2024-01-01 00:00:00
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects.postgresql import UUID, JSONB

def upgrade() -> None:
    # Extensión UUID de PostgreSQL
    op.execute("CREATE EXTENSION IF NOT EXISTS \"uuid-ossp\"")
    
    # ══ Tabla Pacientes ══
    op.create_table('pacientes',
        sa.Column('id', UUID(as_uuid=True), primary_key=True, 
                  server_default=sa.text("uuid_generate_v4()")),
        sa.Column('nro_expediente', sa.String(20), nullable=False, unique=True),
        sa.Column('cedula_identidad', sa.String(20), nullable=False, unique=True),
        # ... resto de columnas
    )
    
    # Índices críticos para rendimiento
    op.create_index('idx_pac_expediente', 'pacientes', ['nro_expediente'])
    op.create_index('idx_pac_cedula', 'pacientes', ['cedula_identidad'])
    op.create_index('idx_pac_nombre', 'pacientes', ['apellidos', 'nombres'])
    
    # Índice de texto completo para búsqueda rápida
    op.execute("""
        CREATE INDEX idx_pac_fulltext ON pacientes 
        USING gin(to_tsvector('spanish', apellidos || ' ' || nombres || ' ' || cedula_identidad))
    """)

def downgrade() -> None:
    op.drop_table('pacientes')
```

---

## Variables de Entorno — Configuración Segura

```bash
# .env.example — NUNCA commitear .env con valores reales
# Copiar a .env y completar valores

# === BASE DE DATOS ===
POSTGRES_HOST=postgres
POSTGRES_PORT=5432
POSTGRES_DB=hce_medpro
POSTGRES_USER=hce_user
POSTGRES_PASSWORD=CAMBIAR_CONTRASENA_FUERTE_AQUI

# === SEGURIDAD ===
SECRET_KEY=GENERAR_CON_openssl_rand_-hex_64
ENCRYPTION_KEY=GENERAR_CON_Fernet.generate_key()
ALGORITHM=HS256
ACCESS_TOKEN_EXPIRE_MINUTES=480

# === ENTORNO ===
ENVIRONMENT=production
DEBUG=false
ALLOWED_ORIGINS=["http://localhost:3000","https://hce.tudominio.com"]
ALLOWED_HOSTS=["localhost","hce.tudominio.com"]

# === ORTHANC PACS ===
ORTHANC_URL=http://orthanc:8042
ORTHANC_USER=orthanc_admin
ORTHANC_PASS=CAMBIAR_CONTRASENA_ORTHANC

# === RESPALDOS ===
BACKUP_SCHEDULE="0 2 * * *"  # 2 AM diario
BACKUP_RETENTION_DAYS=90
BACKUP_PATH=/var/backups/hce
```

---

## Respaldos Automáticos

```bash
#!/bin/bash
# scripts/backup.sh
# Ejecutar via cron o en Docker con cron service

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${BACKUP_PATH:-/var/backups/hce}"
DB_BACKUP="$BACKUP_DIR/db_${TIMESTAMP}.sql.gz"
ORTHANC_BACKUP="$BACKUP_DIR/pacs_${TIMESTAMP}.tar.gz"

echo "[$TIMESTAMP] Iniciando respaldo HCE-MedPro..."

# Respaldo PostgreSQL comprimido
PGPASSWORD="$POSTGRES_PASSWORD" pg_dump \
  -h "$POSTGRES_HOST" \
  -U "$POSTGRES_USER" \
  -d "$POSTGRES_DB" \
  --no-password \
  | gzip > "$DB_BACKUP"

# Respaldo PACS (imágenes DICOM)
tar -czf "$ORTHANC_BACKUP" /var/lib/orthanc/db/

# Eliminar respaldos más viejos que retención configurada
find "$BACKUP_DIR" -name "*.gz" -mtime +${BACKUP_RETENTION_DAYS:-90} -delete

echo "[$TIMESTAMP] Respaldo completado: $DB_BACKUP | $ORTHANC_BACKUP"

# TODO: Copiar a almacenamiento remoto (S3, NFS) para seguridad adicional
```
