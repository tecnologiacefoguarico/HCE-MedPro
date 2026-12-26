# ═══════════════════════════════════════════════════════════
# app/middleware/security_headers.py
# Headers HTTP de seguridad para sistemas médicos
# ═══════════════════════════════════════════════════════════
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    """
    Agrega headers de seguridad a todas las respuestas HTTP.
    CRÍTICO para cumplimiento de seguridad en sistemas médicos.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        response = await call_next(request)

        # Previene que el navegador adivine el tipo MIME
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Protección XSS en navegadores antiguos
        response.headers["X-XSS-Protection"] = "1; mode=block"

        # Previene que la app se cargue en un iframe (Clickjacking)
        response.headers["X-Frame-Options"] = "SAMEORIGIN"

        # Solo HTTPS (activar cuando SSL esté configurado)
        response.headers["Strict-Transport-Security"] = (
            "max-age=31536000; includeSubDomains"
        )

        # Política de referencia
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Política de permisos (deshabilitar APIs no necesarias)
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=(), payment=()"
        )

        # Content Security Policy
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "    # Necesario para OHIF
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; "            # blob: para DICOM
            "frame-src 'self'; "                      # Para OHIF iframe
            "connect-src 'self';"
        )

        return response
