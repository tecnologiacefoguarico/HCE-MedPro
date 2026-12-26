# AGENTS.md — HCE-MedPro

Sistema de Historia Clínica Electrónica | Mastología y Cirugía General | On-Premise Docker

## Arquitectura

```
nginx (SSL) → frontend:3000 | backend:8000 | ohif:80 | orthanc:8042 | whisper:9000
                                    ↓
                              postgres:5432
```

**Redes segmentadas:**
- `hce_front`: nginx, frontend, backend, ohif, orthanc
- `hce_back` (internal): backend, postgres, orthanc, backup, whisper

## Comandos Esenciales

```bash
# Inicio completo
docker compose up -d

# Ver logs
docker compose logs -f backend
docker compose logs -f orthanc

# Ejecutar migraciones manualmente
docker compose exec backend alembic upgrade head

# Crear admin inicial (desarrollo)
docker compose exec backend python -c "import asyncio,bcrypt;from sqlalchemy import select;from app.database import AsyncSessionLocal;from app.models.usuario import Usuario;async def go(): async with AsyncSessionLocal() as db: e=await db.execute(select(Usuario).where(Usuario.correo=='admin@hcemedpro.com')); 
  if not e.scalar_one_or_none(): u=Usuario(correo='admin@hcemedpro.com',nombres='Admin',apellidos='HCE',cedula='12345678',registro_medico='RM-001',password_hash=bcrypt.hashpw(b'Admin123!',bcrypt.gensalt(12)).decode(),rol='ARQUITECTO_SISTEMA',activo=True); db.add(u); await db.commit(); print('OK')
asyncio.run(go())"

# Generar SSL (requiere Docker)
bash scripts/gen-ssl.sh

# Detener
docker compose down
```

## Backend (FastAPI + Python 3.11)

**Entrada:** `backend/app/main.py`

**Estructura:**
```
backend/app/
├── main.py              # Entry point, registra routers
├── config.py            # Pydantic settings (lee .env)
├── database.py          # AsyncSession, get_db()
├── models/              # SQLAlchemy ORM (Paciente, Consulta, Usuario, EstudioDICOM, AuditLog)
├── schemas/             # Pydantic validation
├── routers/             # auth, pacientes, consultas_mastologia, consultas_cirugia, consultas_ginecologia, pacs, admin, voice, adjuntos
├── services/            # clinical_services (BI-RADS/TNM), audit_service, orthanc_service, voice_service
├── middleware/          # Security headers
└── utils/               # JWT, cifrado bcrypt
```

**Endpoints base:** `/api/v1/{router}`

**Auth:** JWT (8 horas) + refresh token (30 días) con rotación. 5 intentos fallidos = bloqueo 30 min.

**Migraciones:** Alembic en `backend/migrations/`. El migrator corre antes del backend en Docker.

## Frontend (React 19 + TypeScript + Vite)

**Entrada:** `frontend/src/main.tsx` → `App.tsx`

**Scripts:**
```bash
cd frontend
npm run dev      # Vite dev server :3000
npm run build    # tsc && vite build (~398KB JS, 6.6KB CSS)
npm run lint     # eslint
```

**Estructura:**
```
frontend/src/
├── App.tsx                  # Router state-based (Login, Dashboard, Pacientes, Mastología, Cirugía, Ginecología, PACS)
├── components/
│   ├── ui/                  # Button, Input, Card (con temas claro/oscuro)
│   ├── clinical/            # Mastograma.tsx (SVG interactivo 5 cuadrantes)
│   ├── pacs/                # OhifViewer.tsx (iframe DICOMweb)
│   ├── adjuntos/            # AdjuntosUploader, AdjuntosGrid, AdjuntoPreviewModal
│   └── voice/               # VoiceRecorder, VoiceTranscriber
├── pages/                   # LoginPage, DashboardPage, PacientesPage, etc.
├── stores/                  # authStore, pacienteStore, themeStore, voiceStore
├── services/api.ts          # Cliente HTTP centralizado
└── types.ts                 # Interfaces clínicas (Paciente, Consulta, BI-RADS, TNM, etc.)
```

**Páginas:**
- `/` → Login (si no hay sesión) o Dashboard
- Dashboard → Navegación a módulos (Pacientes, Mastología, Cirugía, Ginecología, PACS)
- Mastograma → SVG interactivo con editor de hallazgos por cuadrante (CSO/CSI/CII/CIO/Retroareolar)

**Dependencias clave:** React 19, TypeScript 6, Vite 8, Zustand 5, Lucide React

## Base de Datos (PostgreSQL 15)

**Config:** `backend/app/config.py` → `DATABASE_URL` (async), `DATABASE_URL_SYNC` (Alembic)

**Drivers:** asyncpg (runtime), psycopg2-binary (Alembic)

**Tablas:** 9 tablas (pacientes, consultas, consultas_mastologia, consultas_cirugia_general, estudios_dicom, usuarios, refresh_tokens, audit_logs, alembic_version)

## PACS / DICOM

**Orthanc:** `orthanc/orthanc.json` — Puerto 4242 (DICOM), 8042 (web)

**OHIF Viewer:** `ohif/app-config.js` — Configuración DICOMweb

**Usuarios Orthanc:**
- `admin` → interfaz web
- `hce_backend` → backend API
- `ohif_viewer` → OHIF

## Skills de Desarrollo

Activar según tarea en `skills/`:

| Skill | Usar para |
|-------|-----------|
| `hce-clinical-mastologia` | BI-RADS (0-6), TNM (AJCC 8va), IHQ, mastograma, escalas ASA/Charlson |
| `hce-backend-security` | FastAPI, JWT, audit log, cifrado AES-256 |
| `hce-frontend-premium` | Componentes React, TypeScript, tokens CSS |
| `hce-infraestructura-docker` | Docker compose, nginx, SSL, redes |
| `hce-dicom-pacs` | Orthanc API, OHIF, DICOMweb |

## Variables de Entorno Críticas

**Obligatorias en `.env`:**
- `SECRET_KEY` (64+ chars hex)
- `ENCRYPTION_KEY` (Fernet base64)
- `POSTGRES_PASSWORD`
- `ORTHANC_PASS`, `ORTHANC_ADMIN_PASS`, `ORTHANC_OHIF_PASS`, `ORTHANC_DB_PASS`

**Generación:**
```bash
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(64))"
python3 -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"
```

## Convenciones de Código

**Backend:**
- Logging en español: `logger.info("✅ Conexión exitosa")`
- Errores de validación traducidos al español
- Audit log obligatorio en acciones críticas (login, modificaciones, acceso a datos)
- `TimestampMixin` en todos los modelos (created_at, updated_at)

**Frontend:**
- TypeScript estricto
- Componentes en `src/components/`
- Stores Zustand en `src/stores/`

## Validaciones Clínicas (NO negociar)

**BI-RADS:**
- Categorías 0-6 con conducta automática
- 4A/4B/4C/5/6 → confirmación explícita requerida
- La categoría más agresiva predomina en decisión bilateral

**TNM:**
- Solo con biopsia confirmada
- AJCC 8va edición

**IHQ:**
- Requiere biopsia previa
- Subtipo molecular: Luminal A/B, HER2+, Triple Negativo

**Escalas:**
- ASA IV-V → requiere evaluación anestesiológica documentada
- Consentimiento informado obligatorio antes de cirugía

## Seguridad

- HTTPS obligatorio (certificados en `nginx/ssl/`)
- CORS configurado en `.env` (ALLOWED_ORIGINS, ALLOWED_HOSTS)
- Headers de seguridad vía middleware
- Audit log en `models/audit_log.py` con acciones: LOGIN_OK, LOGIN_FALLIDO, CUENTA_BLOQUEADA, TOKEN_RENOVADO, USUARIO_MODIFICADO, DICOM_ASOCIADO, etc.
- Datos sensibles cifrados con AES-256 (ENCRYPTION_KEY)

## Testing

```bash
cd backend
pytest --cov=app
```

**Config:** pytest-asyncio para tests async

## Estado de Fases

> **Documento Central de Memoria y Estado:** Mantener actualizado [docs/estado_proyecto.md](file:///c:/HCE-MedPro/docs/estado_proyecto.md) con cada cambio.

| Fase | Módulo | Estado |
|------|--------|--------|
| 1 | Backend + BD + Auth | ✅ 100% |
| 2 | PACS: Orthanc + OHIF | ✅ 95% |
| 3 | Frontend: UI + Mastograma | ✅ 95% |
| 4.1 | Backend Ginecología y Obstetricia | ✅ 100% |
| 4.2 | Backend Subsistema de Adjuntos | ✅ 100% |
| 4.3 | Backend Subsistema de Voz | ✅ 100% |
| 4.4 | Frontend Ginecología y Obstetricia | ✅ 100% |
| 4.5 | Frontend Subsistema de Adjuntos | ✅ 100% |
| 4.6 | Frontend Subsistema de Voz | ✅ 100% |
| 4.7 | Validación y Documentación | ✅ 100% |
| 4.8 | Estabilización End-to-End (Smoke Test Reparado) | ✅ 100% |
| 4.9 | Reportes PDF (descarga con token URL) | ✅ 100% |
| 4.15 | Nuevos Campos Clínicos Mastología | ✅ 100% |
| 4.16 | Integración Whisper ASR en Formularios Clínicos | ✅ 100% |
| 4.17 | Antecedentes Gineco-Obstétricos, v-NOTES y HL7/FHIR | ✅ 100% |
| 4.18 | Rediseño y Mejora del Diagrama Pélvico Anatómico Interactivo | ✅ 100% |
| 4.19 | Mastograma y Estudios Complementarios en Ginecología | ✅ 100% |

## Próximos Pasos

1. ~~Reconstruir backend con `bcrypt==4.1.2` (fix compatibilidad passlib)~~ ✅
2. ~~Completar formularios Mastología (BI-RADS/TNM/IHQ) y Cirugía (ASA/Charlson)~~ ✅
3. ~~Vista de detalle de paciente con timeline (en progreso)~~ ✅
4. ~~Router `reportes.py` para generación de PDF~~ ✅
5. ~~Añadir contenedor `whisper` a `docker-compose.yml` (Fase 4.3)~~ ✅
6. ~~Frontend Ginecología: tipos, página, rutas, dashboard (Fase 4.4)~~ ✅
7. ~~Frontend Adjuntos: tipos, endpoints API, componentes (Fase 4.5)~~ ✅
8. ~~Frontend Voz: voiceStore, componentes voice/, postAudio (Fase 4.6)~~ ✅
9. ~~Realizar smoke test end-to-end (Fase 4.7)~~ ✅
10. ~~Actualizar AGENTS.md con estado final de Fase 4 (Fase 4.7)~~ ✅
11. ~~Fase 4.8: Estabilización end-to-end (fix buscador, firma, adjuntos, cédula, teléfono)~~ ✅
12. ~~Fase 4.9: Descarga de Reportes PDF con token URL directo~~ ✅
13. ~~Fase 4.15: Campos adicionales de Mastología (Enfermedad actual, notas mama, eco/mamografía, antecedentes oncológicos)~~ ✅
14. ~~Fase 4.16: Integración Whisper ASR con `DictableField` en formularios clínicos~~ ✅
15. ~~Fase 4.17: Antecedentes Gineco-Obstétricos (Patologías crónicas, alergias, antecedentes quirúrgicos, riesgo adherencial, abordaje quirúrgico v-NOTES SEGO 2026, interoperabilidad HL7/FHIR, detalle y reporte PDF)~~ ✅
16. ~~Fase 4.18: Rediseño del Diagrama Pélvico Anatómico (SVG de alta fidelidad, zoom multi-región, presets contextuales, Whisper y reporte PDF)~~ ✅

### Sub-fases 4.x pendientes (pendientes de implementación futura)

| Sub-fase | Descripción | Estado |
|----------|-------------|--------|
| 4.10 | Testing automatizado backend (`pytest --cov=app`) — cobertura de routers de Adjuntos, Voz y Ginecología | ⚠️ Pendiente |
| 4.11 | Backups automáticos programados con script de simulacro de restauración (drill test) | ⚠️ Pendiente |
| 4.12 | Hardening de producción (renovación SSL automatizada, monitoreo Prometheus/Grafana, alertas de disco) | ⚠️ Pendiente |
| 4.13 | Módulo de Reportes/Estadísticas agregadas (pacientes/BI-RADS/estadios por período) | ⚠️ Pendiente |
| 4.14 | Módulo IA Médica Futura (extracción estructurada desde dictados vía Whisper + LLM local) | ⚠️ Pendiente |

## Backend — Módulos Nuevos (Fase 4.1-4.3)

**Ginecología y Obstetricia (4.1):**
- Modelo `ConsultaGinecologiaObstetricia` en `models/models.py` (tabla `consultas_ginecologia_obstetricia`)
- Router `routers/consultas_ginecologia.py` — 5 endpoints (crear, obtener, actualizar, firmar, listar por paciente)
- Schemas en `schemas/consulta.py`: Create/Update/Response con validaciones O-RADS, FIGO, IMC
- Servicios en `clinical_services.py`: `calcular_edad_gestacional`, `evaluar_orads`, `calcular_imc`, `evaluar_figo_endometrio`
- Rol `MEDICO_GINECO_OBSTETRICIA` en `models/usuario.py` y `schemas/auth.py`
- Migración `002_ginecologia_obstetricia.py` (tabla + enums + trigger)

**Adjuntos (4.2):**
- Modelo `AdjuntoConsulta` en `models/models.py` (tabla `adjuntos_consulta`, LargeBinary, soft-delete)
- Router `routers/adjuntos.py` — 6 endpoints (subir, listar, descargar, preview, patch, soft-delete)
- Schemas en `schemas/adjunto.py`
- Config: `ADJUNTOS_MAX_TAMANO_MB`, `ADJUNTOS_MAX_POR_CONSULTA`, `ADJUNTOS_MIMES_PERMITIDOS`
- Audit: `ADJUNTO_CREADO`, `ADJUNTO_DESCARGADO`, `ADJUNTO_ELIMINADO`, recurso `adjunto`

**Voz (4.3):**
- Router `routers/voice.py` — endpoints `/voice/transcribir` y `/voice/extraer`
- Service `services/voice_service.py` — `transcribir_audio` (httpx → Whisper), `extraer_datos_clinicos` (MVP stub)
- Schemas `schemas/voice.py` — `VoiceTranscribeResponse`, `VoiceExtractRequest`, `VoiceExtractResponse`
- Config: `VOICE_MODE_DEFAULT`, `WHISPER_URL`, `WHISPER_TIMEOUT`, `WHISPER_ENABLED`, `VOZ_AUDIT_LOG`
- Audit: acción `DICTADO_TRANSCRITO`
- Columnas `notas_dictado` (Text) + `transcripcion_ia` (JSONB) en `consultas_mastologia`, `consultas_cirugia_general`, `consultas_ginecologia_obstetricia`
- Migración `003_voice_transcription.py`
- Contenedor `whisper` en `docker-compose.yml` (imagen `onerahmet/openai-whisper-asr-webservice:latest`, puerto 9000, red `hce_back`)

**Frontend Voz (4.6):**
- Store `stores/voiceStore.ts` — estado de grabación, transcripción, extracción
- Componente `components/voice/VoiceRecorder.tsx` — grabación desde micrófono + envío a API
- Componente `components/voice/VoiceTranscriber.tsx` — transcripción con botones insertar/extraer
- API integrada via `fetch` directo a `/api/v1/voice/transcribir` para subida de audio + `api.request` para `/api/v1/voice/extraer`

**Estabilización End-to-End (4.8):**
- **Bug `LargeBinary` import** — `backend/app/models/models.py:100` importaba `LargeBinary` desde `sqlalchemy.dialects.postgresql` (incorrecto); corregido a `from sqlalchemy import ... LargeBinary` (tipo genérico). El migrator y backend fallaban con `ImportError` al reconstruir desde cero.
- **Bug formulario Nuevo Paciente** — validador regex de cédula demasiado estricto (`^[VEPJ]-\d{1,2}\.\d{3}\.\d{3}$`) rechazaba cédulas válidas de longitudes distintas; corregido a regex flexible (`^([VEPJ])-([\d.]+)$`) + tabla `PREFIJO_A_TIPO_DOC`. Posteriormente simplificado: el campo cédula solo contiene dígitos formateados con puntos (sin prefijo), con `tipo_documento='CC'` fijo al backend.
- **Bug validador teléfono backend** — `schemas/paciente.py:validar_telefono` eliminaba espacios/guiones/paréntesis/`+` pero NO el punto `.`; el teléfono formateado `0412-428.2821` era rechazado con 422. Corregido añadiendo `\.` al regex `re.sub(r"[\s\-\(\)\+\.]", "", v)`.
- **Bug formateador teléfono frontend** — reescrito para prefijo de 4 + guion, y resto agrupado de a 4 desde la derecha con puntos (`0412-428.2821`).
- **Bug buscador de pacientes** — `PacientesPage.tsx` usaba `p.id_paciente` pero el backend devuelve `p.id`; al hacer clic navegaba a `/pacientes/undefined` (422). Corregido mapeando `p.id → p.id_paciente` al recibir la lista. Además, la construcción de URL `/pacientes${params}&limit=50` generaba `/pacientes&limit=50` (sin `?`) cuando no había búsqueda (404); corregido a `/pacientes/?limit=50` y `/pacientes/?q=...&limit=50`.
- **Bug firma de consulta (queda en Borrador)** — el schema `FirmarInformeRequest` exige `confirmacion: true` (requerido), pero el frontend solo enviaba `{ informe_final: ... }`; el backend respondía 422 y la consulta nunca se firmaba. Corregido añadiendo `confirmacion: true` en `services/api.ts` para las 3 funciones `firmarConsultaMastologia/Cirugia/Ginecologia`.
- **Bug adjuntos no cargan (preview/descarga)** — el frontend pasa el JWT por query string (`<img src="...?token=...">`) porque las etiquetas HTML no pueden inyectar headers HTTP, pero el backend solo aceptaba JWT por header `Authorization: Bearer` → 403 Forbidden. Corregido añadiendo la dependencia `get_current_user_from_request` en `utils/security.py` que lee el token del header **o** del query param `?token=`, y aplicándola a los endpoints `GET /adjuntos/{id}` y `GET /adjuntos/{id}/preview` en `routers/adjuntos.py`.
- **Bug buscador de pacientes por cédula, nombre, apellido o expediente** — El backend solo leía el query param `busqueda` (mientras el frontend enviaba `q`), ignorando cualquier búsqueda enviada desde la UI. Además, la búsqueda SQL de PostgreSQL fallaba en:
  1) Cédula: la BD almacena solo dígitos (`8349529`), por lo que búsquedas con formato de puntos (`8.349.529`) o prefijo (`V-8349529`) arrojaban 0 resultados; corregido limpiando caracteres no numéricos y comparando `replace(replace(cedula, '.', ''), '-', '')`.
  2) Expediente: PostgreSQL `like` es case-sensitive y el backend transformaba el término a minúsculas (`%exp%`), no coincidiendo con `EXP-2026-XXXX`; corregido usando comparación insensible a mayúsculas y eliminación de guiones/espacios.
  3) Nombres/Apellidos: búsquedas compuestas ("María Salazar") o invertidas ("Salazar María") daban 0 resultados porque buscaban en columnas individuales; corregido concatenando columnas y desglosando palabras clave.
  4) Acentos: se habilitó la extensión `unaccent` de PostgreSQL y normalización Unicode para que búsquedas con o sin tilde ("maria" vs "María", "José" vs "Jose") coincidan bidireccionalmente.
  5) Frontend: se agregó debounce de 250ms, botón para limpiar (`X`), spinner de carga e indicador de resultados.
- **Validación de Cédula Única y Alerta Llamativa (Nuevo Paciente)**:
  1) Backend: se agregó el endpoint `GET /api/v1/pacientes/verificar-cedula/{cedula}` antes de `/{id_paciente}` con normalización SQL (`replace(replace(cedula, '.', ''), '-', '')`) para chequeo en tiempo real.
  2) Backend (`POST /api/v1/pacientes/`): la verificación de unicidad compara la cédula limpia e insensible a puntos/guiones, devolviendo código HTTP 409 con detalle completo del paciente existente (`id_paciente`, `nro_expediente`, `nombre_completo`, `cedula_identidad`).
  3) Roles: se incluyó `MEDICO_GINECO_OBSTETRICIA` en los decoradores de `crear_paciente` y `actualizar_paciente`.
  4) Frontend (`NuevoPacientePage.tsx`): verificación reactiva inmediata al salir del campo de cédula (`onBlur={handleCedulaBlur}`) y debounce en segundo plano mientras tipea.
  5) Modal de Alerta Ultra Llamativa: al desenfocar el campo de cédula hacia el campo siguiente, si la cédula ya existe, se abre de inmediato un diálogo modal centrado de alta visibilidad (fondo oscuro difuminado `backdrop-blur`, borde rojo de 3px, resplandor exterior `0 0 60px rgba(239,68,68,0.55)`, ícono `AlertTriangle` de 44px pulsante, ficha de datos del paciente y botones gigantes de acción: **"Abrir Expediente del Paciente"** y **"Corregir Número de Cédula"**).
  6) El campo de cédula en el formulario queda resaltado en rojo con aviso directo, el banner superior permanece visible y el botón de submit se bloquea hasta corregir la cédula.

- **Campos Clínicos Adicionales en Mastología (Fase 4.15)**:
  1) **Enfermedad Actual**: campo tipo textarea ubicado inmediatamente después de "Motivo Detallado" en el Step 1 de `ConsultaMastologiaPage.tsx`. Columna `enfermedad_actual` (Text) en `consultas_mastologia`, schema y reportes.
  2) **Observación Adicional en Mastograma**: en `Mastograma.tsx`, textarea interactivo disponible por cada mama (`mama_derecha` y `mama_izquierda`) dentro de `mastograma_data` (JSONB).
  3) **Estudios Complementarios y Exámenes Especiales**: sección ubicada debajo del Mastograma interactivo en Step 2 con campos textarea para `Eco mamario` (columna `eco_mamario` Text) y `Mamografía` (columna `mamografia` Text), orientados a registrar hallazgos observados en estudios de imagen y revisión directa.
  4) **Nota Adicional BI-RADS (ACR)**: campo textarea ubicado debajo del bloque de evaluación BI-RADS (columna `nota_adicional_birads` Text).
  5) **Migración Alembic 005**: `005_mastologia_nuevos_campos.py` aplicada exitosamente en PostgreSQL.
  6) **Detalle de Consulta y Reporte PDF**: `ConsultaDetallePage.tsx` y `reportes.py` actualizados para desplegar e imprimir las nuevas secciones y campos.

- **Integración Whisper ASR en Formularios Clínicos (Fase 4.16)**:
  1) **Infraestructura y Redes Docker**: contenedor `hce-whisper` reconfigurado en `docker-compose.yml` con conexión dual a `hce_front` y `hce_back` para resolución de nombres DNS, y volumen persistente `hce_whisper_models:/root/.cache/whisper` para almacenar el modelo `base` de Whisper una sola vez. Contenedor validado en estado `healthy`.
  2) **Backend `voice_service.py`**: corregido el envío multipart a `onerahmet/openai-whisper-asr-webservice` utilizando el campo `audio_file` (en lugar de `audio`) con parámetros de query `task=transcribe`, `language=es`, `output=json`, `encode=true`. Captura de excepciones con código HTTP 503 en caso de indisponibilidad.
  3) **Componente `DictableField.tsx`**: componente reusable de interfaz que integra textarea con botón de dictado inline:
     - Feedback reactivo en tiempo real con Web Audio API (`AnalyserNode`) que modula barras de volumen mientras el médico dicta.
     - Grabación con `MediaRecorder` (`audio/webm` u `opus`), contador en vivo y botón de parada/cancelación.
     - Inserción inteligente `append` que concatena el nuevo texto dictado con puntuación y mayúsculas sin borrar notas previas.
     - Indicador visual de transcripción en curso con `Loader2` y mensaje de confirmación temporal tras el dictado.
  4) **Integración en Formularios Clínicos**:
     - `ConsultaMastologiaPage.tsx`: Motivo Detallado, Enfermedad Actual, Parentesco/Edad en cáncer familiar, Eco mamario, Mamografía, Justificación BI-RADS, Nota adicional BI-RADS y Plan de Manejo.
     - `ConsultaCirugiaPage.tsx`: Motivo de Consulta, Enfermedad Actual, Cirugías previas, Medicación habitual, Justificación ASA, Reporte de Imagenología, Evaluación directa de imágenes, Exámenes especiales, Plan terapéutico y Observaciones.
     - `ConsultaGinecologiaPage.tsx`: Motivo de Consulta, Enfermedad Actual y Plan terapéutico.
  5) **Validación End-to-End**: compilación Vite de producción (`dist/assets/index-CJKVZ3Nw.js`) con 0 errores TypeScript, desplegada en `hce-frontend` y verificada con prueba de audio sintético WAV a través de la red docker interna.

- **Antecedentes Gineco-Obstétricos, v-NOTES e Interoperabilidad HL7/FHIR (Fase 4.17)**:
  1) **Estructura Clínica en Frontend (`ConsultaGinecologiaPage.tsx`)**:
     - Bloque jerárquico en Step 2: "1. Antecedentes Personales, Quirúrgicos e Informática Médica".
     - **Patologías Crónicas Relevantes**: textarea asistido por voz con `DictableField`.
     - **Alergias (Fármacos / Látex / Otros)**: selector toggle `[Niega] / [Sí]` con campo descriptivo condicional dictable.
     - **Antecedentes Quirúrgicos Pélvicos/Abdominales**: textarea asistido por voz.
     - **Riesgo Adherencial Estimado**: selector de triada con badges interactivos `[Bajo] / [Moderado] / [Alto]` codificados por severidad visual.
     - **Preferencia de Abordaje Quirúrgico**: selector con soporte a evidencia científica: `v-NOTES (Evidencia SEGO 2026)`, `Laparoscopia`, `Cirugía Robótica (Histerectomía)`, `Minilaparotomía`.
     - **Procedimientos Previos**: campo dictable con `DictableField`.
     - **Insignia y Compatibilidad HL7/FHIR**: tarjeta informativa con badge azul FHIR R4 documentando compatibilidad para interoperabilidad y mapeo a recursos `Condition`, `AllergyIntolerance` y `Procedure`.
  2) **Persistencia y Modelado Backend**:
     - Corrección en `backend/app/models/models.py`: adición de `"Ginecología y Obstetricia"` en el enum SQLAlchemy `Consulta.especialidad`.
     - Esquema Pydantic (`schemas/consulta.py`): mapeo validado de `antecedentes_personales` (JSONB con patologías, alergias, quirúrgicos, riesgo adherencial y procedimientos previos), `preferencia_abordaje_quirurgico` y `hl7_fhir_compatible`.
  3) **Vista de Detalle Clínico (`ConsultaDetallePage.tsx`)**:
     - Tarjeta destacada con desglose completo de antecedentes, alergias con alerta ámbar, badges de riesgo adherencial coloreados y bloque de abordaje quirúrgico sugerido.
  4) **Reporte Oficial PDF (`backend/app/routers/reportes.py`)**:
     - Endpoint `GET /api/v1/reportes/ginecologia/{id_consulta}` con tipografía médica, bloque estructurado de antecedentes personales y quirúrgicos, abordaje v-NOTES/SEGO 2026, nota de interoperabilidad HL7/FHIR, examen físico, O-RADS/FIGO y firma digital del especialista.
     - Corrección del enum de auditoría a `recurso="informe"`.
  5) **Pruebas End-to-End**: Creación de consulta con antecedentes por API (HTTP 201) y verificación de renderizado de reporte PDF completo (HTTP 200).

- **Rediseño y Mejora del Diagrama Pélvico Anatómico Interactivo (Fase 4.18)**:
  1) **Componente Vectorial Anatómico (`PelvisDiagrama.tsx`)**:
     - Lienzo SVG ampliado (`viewBox="0 0 800 560"`) con cuadrícula de fondo milimétrica médica, sombras suaves y degradados volumétricos por órgano.
     - 8 Zonas anatómicas nítidamente diferenciadas: Miometrio Uterino (`#e11d48`), Cavidad Endometrial (`#f43f5e`), Anexos Bilaterales / Ovarios y Trompas (`#06b6d4`), Fondo de Saco de Douglas (`#f59e0b`), Cérvix con Orificio Cervical Externo (`#c026d3`), Canal Vaginal con pliegues rugosos (`#8b5cf6`) y Genitales Externos / Vulva e Introito (`#ec4899`).
     - Modos de visualización con zoom inteligente: `Vista Completa`, `Pelvis Interna (Útero/Anexos)` y `Genitales y Canal Vaginal`.
     - Pines pulsantes animados con conteo de hallazgos superpuestos directamente sobre el órgano anatómico correspondiente.
     - Formulario lateral de captura rápida con presets contextuales según la estructura seleccionada, selector de severidad (`Leve`, `Moderado`, `Severo`), tamaño estimado en mm y dictado por voz Whisper ASR con `DictableField`.
  2) **Persistencia y Detalle Clínico**:
     - `ConsultaGinecologiaPage.tsx`: Estructuración automática de `examen_pelvico` con el listado de hallazgos, total y fecha en formato JSONB.
     - `ConsultaDetallePage.tsx`: Tarjeta clínica estilizada para el Examen Pélvico con badges de lateralidad por órgano, etiquetas de severidad y medidas.
     - `reportes.py`: Inclusión de la sección oficial "4. Examen Pélvico e Inspección Ginecológica" en el PDF generado con tabla descriptiva de hallazgos.

- **Mastograma Interactivo y Estudios Complementarios en Ginecología (Fase 4.19)**:
  1) **Mastograma Interactivo en Ginecología**:
     - Integración del componente `Mastograma.tsx` en el Step 3 de `ConsultaGinecologiaPage.tsx`, ubicado inmediatamente después del Examen Pélvico Interactivo.
     - Evaluación por cuadrantes (CSE, CSI, CII, CIE, retroareolar), piel, pezón, simetría y campo de observación adicional interactiva para cada mama.
     - Persistencia en la columna `examen_mamario` (JSONB).
  2) **Estudios Complementarios y Exámenes Especiales**:
     - Sección estructurada en el Step 4 de `ConsultaGinecologiaPage.tsx` ubicada antes de "Diagnósticos CIE-10".
     - Selectores interactivos para 6 modalidades: `Ecografía`, `Ecografía Doppler`, `Resonancia magnética`, `Tomografía computarizada`, `Mamografía` e `Histerosalpingografía (HSG)`.
     - Área de descripción de hallazgos asistida por voz con `DictableField` (Whisper ASR) e input de fecha de realización de estudios.
     - Persistencia en la nueva columna `estudios_complementarios` (JSONB) en la tabla `consultas_ginecologia_obstetricia`.
  3) **Visualización en Detalle de Consulta (`ConsultaDetallePage.tsx`)**:
     - Cards clínicas dedicadas para "Examen Físico Mamario (Mastograma)" y "Estudios Complementarios y Exámenes Especiales" con badges de modalidades evaluadas y desglose simétrico de mamas.
  4) **Reporte Oficial PDF (`backend/app/routers/reportes.py`)**:
     - Incorporación de las secciones oficiales "5. Examen Físico Mamario (Mastograma)" y "6. Estudios Complementarios y Exámenes Especiales" con formato tabular médico, modalidades seleccionadas y descripción clínica de los hallazgos.
  5) **Pruebas End-to-End**: Creación de consulta ginecológica completa vía API, verificación de persistencia JSONB y validación de generación del reporte PDF con HTTP 200.

