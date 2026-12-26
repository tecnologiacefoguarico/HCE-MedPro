# ═══════════════════════════════════════════════════════════
# app/routers/auth.py — Endpoints de Autenticación
# Sistema de Historia Clínica Electrónica — HCE-MedPro
#
# Implementa:
#   POST /api/v1/auth/login
#   POST /api/v1/auth/refresh
#   POST /api/v1/auth/logout
#   POST /api/v1/auth/cambiar-contrasena
#   GET  /api/v1/auth/yo    (perfil del usuario actual)
# ═══════════════════════════════════════════════════════════
from datetime import datetime, timezone, timedelta
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
import logging

from app.database import get_db
from app.models.usuario import Usuario, RefreshToken
from app.models.audit_log import AccionAudit
from app.schemas.auth import (
    LoginRequest,
    TokenResponse,
    UsuarioTokenInfo,
    RefreshRequest,
    CambiarPasswordRequest,
    MensajeResponse,
    UsuarioResponse,
)
from app.utils.security import (
    verify_password,
    hash_password,
    create_access_token,
    create_refresh_token,
    decode_token,
    get_current_user,
    require_roles,
)
from app.services.audit_service import registrar_evento, registrar_evento_critico
from app.config import settings

router = APIRouter(prefix="/auth", tags=["Autenticación"])
logger = logging.getLogger(__name__)

# ── Constantes ────────────────────────────────────────────────
MAX_INTENTOS_FALLIDOS = 5
MINUTOS_BLOQUEO_TEMPORAL = 30


# ════════════════════════════════════════════════════════════════
# POST /auth/login
# ════════════════════════════════════════════════════════════════
@router.post(
    "/login",
    response_model=TokenResponse,
    summary="Iniciar sesión",
    description="""
    Autentica al usuario con correo y contraseña.
    
    **Seguridad:**
    - Bloqueo automático tras 5 intentos fallidos consecutivos.
    - El bloqueo dura 30 minutos o hasta desbloqueo manual por el administrador.
    - Todos los intentos (exitosos y fallidos) se registran en la bitácora.
    """,
)
async def login(
    datos: LoginRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:

    # 1. Buscar usuario por correo
    result = await db.execute(
        select(Usuario).where(
            Usuario.correo == datos.correo.lower().strip()
        )
    )
    usuario = result.scalar_one_or_none()

    # 2. Verificar existencia del usuario (sin revelar si existe o no)
    if not usuario:
        await registrar_evento(
            db=db,
            accion=AccionAudit.LOGIN_FALLIDO,
            recurso="sistema",
            exitoso=False,
            request=request,
            mensaje_error=f"Usuario no encontrado: {datos.correo}",
            metadatos={"correo_intento": datos.correo},
        )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Credenciales inválidas. Verifique su correo y contraseña.",
        )

    # 3. Verificar si la cuenta está activa
    if not usuario.activo:
        await registrar_evento_critico(
            db=db,
            accion=AccionAudit.LOGIN_FALLIDO,
            recurso="sistema",
            usuario=usuario,
            request=request,
            metadatos={"razon": "cuenta_inactiva"},
        )
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Su cuenta está desactivada. Contacte al administrador del sistema.",
        )

    # 4. Verificar si la cuenta está bloqueada
    if usuario.esta_bloqueado:
        await registrar_evento(
            db=db,
            accion=AccionAudit.LOGIN_FALLIDO,
            recurso="sistema",
            exitoso=False,
            usuario=usuario,
            request=request,
            mensaje_error="Cuenta bloqueada por múltiples intentos fallidos",
            metadatos={"bloqueado_hasta": str(usuario.bloqueado_hasta)},
        )
        raise HTTPException(
            status_code=status.HTTP_423_LOCKED,
            detail=(
                f"Cuenta bloqueada por {MAX_INTENTOS_FALLIDOS} intentos fallidos. "
                "Contacte al administrador o espere el tiempo de bloqueo temporal."
            ),
        )

    # 5. Verificar contraseña
    if not verify_password(datos.password, usuario.password_hash):
        # Incrementar contador de intentos fallidos
        nuevo_intento = usuario.intentos_fallidos + 1
        updates: dict = {"intentos_fallidos": nuevo_intento}

        if nuevo_intento >= MAX_INTENTOS_FALLIDOS:
            # Bloquear cuenta
            updates["bloqueado"] = True
            updates["bloqueado_hasta"] = datetime.now(timezone.utc) + timedelta(
                minutes=MINUTOS_BLOQUEO_TEMPORAL
            )
            await db.execute(update(Usuario).where(Usuario.id == usuario.id).values(**updates))
            await registrar_evento_critico(
                db=db,
                accion=AccionAudit.CUENTA_BLOQUEADA,
                recurso="usuario",
                usuario=usuario,
                id_recurso=str(usuario.id),
                request=request,
                metadatos={"intentos": nuevo_intento},
            )
            raise HTTPException(
                status_code=status.HTTP_423_LOCKED,
                detail=(
                    f"Cuenta bloqueada por {MAX_INTENTOS_FALLIDOS} intentos fallidos. "
                    f"Se desbloqueará automáticamente en {MINUTOS_BLOQUEO_TEMPORAL} minutos "
                    "o puede solicitar desbloqueo al administrador."
                ),
            )
        else:
            await db.execute(update(Usuario).where(Usuario.id == usuario.id).values(**updates))
            await registrar_evento(
                db=db,
                accion=AccionAudit.LOGIN_FALLIDO,
                recurso="sistema",
                exitoso=False,
                usuario=usuario,
                request=request,
                mensaje_error="Contraseña incorrecta",
                metadatos={
                    "intentos": nuevo_intento,
                    "restantes": MAX_INTENTOS_FALLIDOS - nuevo_intento
                },
            )
            restantes = MAX_INTENTOS_FALLIDOS - nuevo_intento
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail=(
                    f"Credenciales inválidas. "
                    f"Le quedan {restantes} intento(s) antes del bloqueo."
                ),
            )

    # 6. Login exitoso — Resetear intentos fallidos y actualizar ultimo_login
    await db.execute(
        update(Usuario).where(Usuario.id == usuario.id).values(
            intentos_fallidos=0,
            bloqueado=False,
            bloqueado_hasta=None,
            ultimo_login=datetime.now(timezone.utc),
        )
    )

    # 7. Generar tokens
    access_token = create_access_token(data={
        "sub": str(usuario.id),
        "rol": usuario.rol,
        "correo": usuario.correo,
    })

    token_raw, token_hash = create_refresh_token(str(usuario.id))

    # 8. Persistir refresh token en BD
    ip = (
        request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or (request.client.host if request.client else None)
    )
    refresh_db = RefreshToken(
        id_usuario=usuario.id,
        token_hash=token_hash,
        ip_origen=ip,
        user_agent=request.headers.get("User-Agent", "")[:300],
        expira_en=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(refresh_db)

    # 9. Registrar en auditoría
    await registrar_evento(
        db=db,
        accion=AccionAudit.LOGIN_OK,
        recurso="sistema",
        exitoso=True,
        usuario=usuario,
        request=request,
        metadatos={"rol": usuario.rol},
    )

    logger.info(f"Login exitoso: {usuario.correo} | rol={usuario.rol}")

    return TokenResponse(
        access_token=access_token,
        refresh_token=token_raw,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        usuario=UsuarioTokenInfo(
            id=usuario.id,
            nombres=usuario.nombres,
            apellidos=usuario.apellidos,
            correo=usuario.correo,
            rol=usuario.rol,
            especialidad=usuario.especialidad,
        ),
    )


# ════════════════════════════════════════════════════════════════
# POST /auth/refresh
# ════════════════════════════════════════════════════════════════
@router.post(
    "/refresh",
    response_model=TokenResponse,
    summary="Renovar access token",
    description="Usa el refresh token para obtener un nuevo access token. El refresh token se invalida y se genera uno nuevo (rotación).",
)
async def renovar_token(
    datos: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
) -> TokenResponse:

    # Buscar el refresh token en BD (verificando que no esté usado/revocado)
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.usado == False,
            RefreshToken.revocado == False,
        )
    )
    tokens = result.scalars().all()

    # Verificar el token por hash (no hay búsqueda directa por token raw)
    token_encontrado: Optional[RefreshToken] = None
    for rt in tokens:
        if verify_password(datos.refresh_token, rt.token_hash):
            token_encontrado = rt
            break

    if not token_encontrado or not token_encontrado.es_valido:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token inválido, expirado o ya utilizado.",
        )

    # Cargar usuario
    result_u = await db.execute(
        select(Usuario).where(
            Usuario.id == token_encontrado.id_usuario,
            Usuario.activo == True,
        )
    )
    usuario = result_u.scalar_one_or_none()

    if not usuario or usuario.esta_bloqueado:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Usuario inactivo o bloqueado.",
        )

    # Marcar token anterior como usado (rotación)
    await db.execute(
        update(RefreshToken)
        .where(RefreshToken.id == token_encontrado.id)
        .values(usado=True)
    )

    # Generar nuevos tokens
    access_token = create_access_token(data={
        "sub": str(usuario.id),
        "rol": usuario.rol,
        "correo": usuario.correo,
    })
    token_raw, token_hash = create_refresh_token(str(usuario.id))

    ip = (
        request.headers.get("X-Forwarded-For", "").split(",")[0].strip()
        or (request.client.host if request.client else None)
    )

    nuevo_refresh = RefreshToken(
        id_usuario=usuario.id,
        token_hash=token_hash,
        ip_origen=ip,
        user_agent=request.headers.get("User-Agent", "")[:300],
        expira_en=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    db.add(nuevo_refresh)

    await registrar_evento(
        db=db,
        accion=AccionAudit.TOKEN_RENOVADO,
        recurso="sistema",
        exitoso=True,
        usuario=usuario,
        request=request,
    )

    return TokenResponse(
        access_token=access_token,
        refresh_token=token_raw,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        usuario=UsuarioTokenInfo(
            id=usuario.id,
            nombres=usuario.nombres,
            apellidos=usuario.apellidos,
            correo=usuario.correo,
            rol=usuario.rol,
            especialidad=usuario.especialidad,
        ),
    )


# ════════════════════════════════════════════════════════════════
# POST /auth/logout
# ════════════════════════════════════════════════════════════════
@router.post(
    "/logout",
    response_model=MensajeResponse,
    summary="Cerrar sesión",
    description="Revoca el refresh token de la sesión actual. El access token expira naturalmente.",
)
async def logout(
    datos: RefreshRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
) -> MensajeResponse:

    # Revocar el refresh token enviado
    result = await db.execute(
        select(RefreshToken).where(
            RefreshToken.id_usuario == usuario.id,
            RefreshToken.usado == False,
            RefreshToken.revocado == False,
        )
    )
    tokens = result.scalars().all()

    for rt in tokens:
        if verify_password(datos.refresh_token, rt.token_hash):
            await db.execute(
                update(RefreshToken)
                .where(RefreshToken.id == rt.id)
                .values(revocado=True)
            )
            break

    await registrar_evento(
        db=db,
        accion=AccionAudit.LOGOUT,
        recurso="sistema",
        exitoso=True,
        usuario=usuario,
        request=request,
    )

    logger.info(f"Logout: {usuario.correo}")
    return MensajeResponse(mensaje="Sesión cerrada correctamente.")


# ════════════════════════════════════════════════════════════════
# POST /auth/cambiar-contrasena
# ════════════════════════════════════════════════════════════════
@router.post(
    "/cambiar-contrasena",
    response_model=MensajeResponse,
    summary="Cambiar contraseña",
    description="Permite al usuario autenticado cambiar su propia contraseña. Requiere la contraseña actual.",
)
async def cambiar_contrasena(
    datos: CambiarPasswordRequest,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario: Usuario = Depends(get_current_user),
) -> MensajeResponse:

    # Verificar contraseña actual
    if not verify_password(datos.password_actual, usuario.password_hash):
        await registrar_evento(
            db=db,
            accion=AccionAudit.LOGIN_FALLIDO,
            recurso="usuario",
            exitoso=False,
            usuario=usuario,
            id_recurso=str(usuario.id),
            request=request,
            mensaje_error="Contraseña actual incorrecta en cambio de contraseña",
        )
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La contraseña actual es incorrecta.",
        )

    # Prevenir reutilización de la misma contraseña
    if verify_password(datos.password_nuevo, usuario.password_hash):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="La nueva contraseña no puede ser igual a la contraseña actual.",
        )

    # Actualizar contraseña
    nuevo_hash = hash_password(datos.password_nuevo)
    await db.execute(
        update(Usuario).where(Usuario.id == usuario.id).values(
            password_hash=nuevo_hash,
            ultimo_cambio_password=datetime.now(timezone.utc),
        )
    )

    # Revocar TODOS los refresh tokens activos (invalidar todas las sesiones)
    await db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.id_usuario == usuario.id,
            RefreshToken.revocado == False,
        )
        .values(revocado=True)
    )

    await registrar_evento(
        db=db,
        accion=AccionAudit.USUARIO_MODIFICADO,
        recurso="usuario",
        exitoso=True,
        usuario=usuario,
        id_recurso=str(usuario.id),
        request=request,
        metadatos={"cambio": "password"},
    )

    logger.info(f"Contraseña cambiada: {usuario.correo}")
    return MensajeResponse(mensaje="Contraseña actualizada correctamente. Por seguridad, inicie sesión nuevamente.")


# ════════════════════════════════════════════════════════════════
# GET /auth/yo
# ════════════════════════════════════════════════════════════════
@router.get(
    "/yo",
    response_model=UsuarioResponse,
    summary="Perfil del usuario actual",
    description="Retorna los datos del usuario autenticado a partir del JWT.",
)
async def perfil_actual(
    usuario: Usuario = Depends(get_current_user),
) -> UsuarioResponse:
    return UsuarioResponse.model_validate(usuario)
