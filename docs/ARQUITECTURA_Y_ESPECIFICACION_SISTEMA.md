# Documentación Técnica Integral — HCE-MedPro v2.0

**Sistema de Historia Clínica Electrónica On-Premise**  
**Especialidades:** Mastología · Cirugía General · Ginecología y Obstetricia  
**Última actualización:** 2026-12-25 (basada en análisis integral del código fuente)

---

## Tabla de Contenidos

1. [Visión General y Arquitectura de Infraestructura](#1-visión-general-y-arquitectura-de-infraestructura)
2. [Organización del Proyecto](#2-organización-del-proyecto)
3. [Base de Datos y Modelo Relacional (PostgreSQL 15)](#3-base-de-datos-y-modelo-relacional-postgresql-15)
4. [Seguridad, Control de Acceso (RBAC) y Auditoría](#4-seguridad-control-de-acceso-rbac-y-auditoría)
5. [Especificación Detallada por Módulo (Campos, Validaciones e Interactividad)](#5-especificación-detallada-por-módulo-campos-validaciones-e-interactividad)
   - [5.1 Autenticación y Administración](#51-autenticación-y-administración)
   - [5.2 Pacientes y Expediente Único](#52-pacientes-y-expediente-único)
   - [5.3 Mastología](#53-mastología)
   - [5.4 Cirugía General](#54-cirugía-general)
   - [5.5 Ginecología y Obstetricia](#55-ginecología-y-obstetricia)
   - [5.6 Subsistema PACS / DICOM y Visor OHIF](#56-subsistema-pacs--dicom-y-visor-ohif)
   - [5.7 Subsistema de Adjuntos Clínicos](#57-subsistema-de-adjuntos-clínicos)
   - [5.8 Subsistema de Voz y Transcripción ASR (Whisper)](#58-subsistema-de-voz-y-transcripción-asr-whisper)
   - [5.9 Reportes PDF y Cierre Clínico (Firma Digital)](#59-reportes-pdf-y-cierre-clínico-firma-digital)
6. [Flujos Operativos y Clínicos End-to-End](#6-flujos-operativos-y-clínicos-end-to-end)
7. [Respaldos, Retención y Operación](#7-respaldos-retención-y-operación)

---

## 1. Visión General y Arquitectura de Infraestructura

**HCE-MedPro** es una plataforma de Historia Clínica Electrónica **on-premise** containerizada con Docker Compose, diseñada bajo la **Ley del Expediente Único** en 3 capas:
1. **Capa 1 — Paciente (`pacientes`):** Identidad única irrepetible, número secuencial de expediente y datos demográficos.
2. **Capa 2 — Consulta Base (`consultas`):** Raíz cronológica común a todas las especialidades (médico, fecha, tipo, motivo, firma digital).
3. **Capa 3 — Especialización (`consultas_mastologia`, `consultas_cirugia_general`, `consultas_ginecologia_obstetricia`):** Datos clínicos, motores deterministas, diagramas vectoriales y JSONB específicos de cada rama médica.

### Topología de Contenedores y Redes (`docker-compose.yml`)

```mermaid
flowchart TB
    Client["Navegador Web / Equipos Médicos DICOM"] -->|HTTPS 443 / HTTP 80->301| Nginx["hce-nginx (nginx:1.25-alpine)"]
    Client -->|DICOM TCP 4242| Orthanc

    subgraph hce_front ["Red hce_front (Bridge)"]
        Nginx -->|"/"| Frontend["hce-frontend (:3000) React 19 + Vite 8"]
        Nginx -->|"/api/"| Backend["hce-backend (:8000) FastAPI + Python 3.11"]
        Nginx -->|"/viewer/"| OHIF["hce-ohif (:80) OHIF Viewer v3.8.0"]
        Nginx -->|"/pacs/"| Orthanc["hce-orthanc (:8042 / :4242) Orthanc 24.4.0"]
    end

    subgraph hce_back ["Red hce_back (Internal: true — Sin salida a Internet)"]
        Backend --> Postgres["hce-postgres (:5432) PostgreSQL 15-alpine"]
        Backend -->|"POST /asr"| Whisper["hce-whisper (:9000) Whisper ASR base"]
        Backend -->|"HTTP Basic"| Orthanc
        Orthanc -->|"Índice DICOM (orthanc_db)"| Postgres
        Migrator["hce-migrator (alembic upgrade head)"] --> Postgres
        Backup["hce-backup (crond 02:00 / 14:00)"] --> Postgres
        Backup --> Orthanc
    end
```

### Inventario de Servicios

| Servicio / Contenedor | Imagen / Stack | Puertos | Redes | Función Principal |
| :--- | :--- | :--- | :--- | :--- |
| `hce-nginx` | `nginx:1.25-alpine` | `80`, `443` | `hce_front` | Reverse proxy TLS 1.2/1.3, redirección HTTP→HTTPS, headers de seguridad, `client_max_body_size 500M` para DICOM. |
| `hce-frontend` | React 19 + TS + Vite 8 | `3000` (interno) | `hce_front` | SPA clínica, formularios wizard, diagramas SVG interactivos, captura de audio web. |
| `hce-migrator` | Backend image | — | `hce_back` | Ejecuta `alembic upgrade head` antes de iniciar el backend. |
| `hce-backend` | FastAPI + SQLAlchemy Async | `8000` (interno) | `hce_front`, `hce_back` | API REST `/api/v1/*`, motores clínicos, seguridad JWT/RBAC, reportes PDF, bridge PACS y Whisper. |
| `hce-postgres` | `postgres:15-alpine` | `127.0.0.1:5432` | `hce_back` | Almacena `hce_medpro` (datos clínicos + binarios de adjuntos) y `orthanc_db` (índice PACS). Zona horaria `America/Bogota`. |
| `hce-orthanc` | `orthancteam/orthanc:24.4.0` | `127.0.0.1:8042`, `4242` | `hce_front`, `hce_back` | Servidor PACS DICOM (AET: `HCEMEDPRO`) con plugins PostgreSQL y DICOMweb (`/dicom-web/`, `/wado`). |
| `hce-ohif` | `ohif/app:v3.8.0` | `80` (interno) | `hce_front` | Visor radiológico web conectado a Orthanc vía `/pacs/dicom-web`. |
| `hce-whisper` | `onerahmet/openai-whisper-asr-webservice` | `127.0.0.1:9000` | `hce_front`, `hce_back` | Transcripción ASR 100% local (modelo `base`, `openai_whisper`, idioma español). |
| `hce-backup` | `postgres:15-alpine` + `dcron` | — | `hce_back` | Respaldos programados a las `02:00` y `14:00` de ambas BDs + archivos de Orthanc con retención configurable (90 días). |

---

## 2. Organización del Proyecto

```text
c:\HCE-MedPro\
├── docker-compose.yml              # Orquestación multi-contenedor y redes segmentadas
├── .env                            # Variables críticas (DB, JWT, Fernet, Orthanc, Whisper)
├── AGENTS.md                       # Guía operativa y registro de fases
├── backend/
│   ├── Dockerfile & requirements.txt
│   ├── alembic.ini & migrations/versions/   # 001..006 + e02cbb985519
│   └── app/
│       ├── main.py                 # Entry point FastAPI, middlewares, exception handlers, /health
│       ├── config.py               # Pydantic BaseSettings (.env)
│       ├── database.py             # AsyncEngine, AsyncSessionLocal, TimestampMixin, init_db (unaccent)
│       ├── middleware/security_headers.py   # CSP, HSTS, X-Frame-Options, Permissions-Policy
│       ├── models/
│       │   ├── models.py           # Paciente, Consulta, ConsultaMastologia, ConsultaCirugiaGeneral,
│       │   │                       # ConsultaGinecologiaObstetricia, EstudioDICOM, AdjuntoConsulta
│       │   ├── usuario.py          # Usuario, RefreshToken, ROLES_VALIDOS
│       │   └── audit_log.py        # AuditLog, AccionAudit, ACCIONES_ENUM, RECURSOS_ENUM
│       ├── schemas/                # Validación Pydantic v2 (auth, paciente, consulta, adjunto, pacs, voice)
│       ├── routers/                # 10 routers REST bajo /api/v1
│       ├── services/               # clinical_services, audit_service, orthanc_service, voice_service
│       └── utils/security.py       # bcrypt(12), JWT HS256, Fernet AES-256, RBAC dependencies
├── frontend/
│   └── src/
│       ├── App.tsx                 # BrowserRouter y guardas de sesión
│       ├── index.css & App.css     # Tokens CSS (claro/oscuro) y clase .dictable-textarea
│       ├── types.ts                # Interfaces TypeScript estrictas
│       ├── services/api.ts         # ApiClient con auto-refresh JWT y wrappers por endpoint
│       ├── stores/                 # authStore, pacienteStore, themeStore, voiceStore (Zustand 5)
│       ├── utils/storage.ts        # Abstracción de almacenamiento de sesión
│       ├── components/
│       │   ├── Header.tsx          # Barra superior, rol badge, cambio de tema, logout
│       │   ├── ui/                 # Button, Card, Input, Section
│       │   ├── clinical/           # Mastograma.tsx, PelvisDiagrama.tsx
│       │   ├── pacs/               # OhifViewer.tsx, EstudioThumbnails
│       │   ├── adjuntos/           # AdjuntosUploader, AdjuntosGrid, AdjuntoPreviewModal, Badge
│       │   └── voice/              # DictableField, VoiceRecorder, VoiceTranscriber
│       └── pages/                  # Login, Dashboard, Pacientes, NuevoPaciente, SeleccionarEspecialidad,
│                                   # PacienteDetalle, ConsultaMastologia, ConsultaCirugia,
│                                   # ConsultaGinecologia, ConsultaDetalle
├── database/init/init-db.sql       # Inicialización de usuario y BD orthanc_db
├── nginx/                          # nginx.conf, conf.d/hce.conf, ssl/ (hce.crt, hce.key)
├── orthanc/orthanc.json            # Configuración AET, modalidades, PostgreSQL index, DICOMweb
├── ohif/app-config.js              # DataSource DICOMweb, credenciales ohifviewer y hotkeys
├── scripts/                        # backup.sh, gen-ssl.sh, gen-ssl.ps1, validar-conectividad.ps1
└── docs/                           # Documentación clínica, arquitectura y estado del proyecto
```

---

## 3. Base de Datos y Modelo Relacional (PostgreSQL 15)

El sistema utiliza **dos bases de datos** en la misma instancia PostgreSQL 15 (`hce-postgres`):
1. `hce_medpro` (usuario `hce_user`): 10 tablas de aplicación + `alembic_version`.
2. `orthanc_db` (usuario `orthanc_user`): índice relacional gestionado por el plugin `libOrthancPostgreSQL.so`.

Extensiones activadas en `hce_medpro`: `uuid-ossp`, `pg_trgm`, `unaccent`.

### Diagrama Entidad-Relación (ER)

```mermaid
erDiagram
    usuarios ||--o{ refresh_tokens : "posee sesiones"
    usuarios ||--o{ consultas : "atiende (RESTRICT)"
    usuarios ||--o{ adjuntos_consulta : "sube (RESTRICT)"
    usuarios ||--o{ audit_logs : "genera (SET NULL)"

    pacientes ||--o{ consultas : "tiene expediente (RESTRICT)"

    consultas ||--o| consultas_mastologia : "especializa 1:1 (CASCADE)"
    consultas ||--o| consultas_cirugia_general : "especializa 1:1 (CASCADE)"
    consultas ||--o| consultas_ginecologia_obstetricia : "especializa 1:1 (CASCADE)"
    consultas ||--o{ estudios_dicom : "vincula (CASCADE)"
    consultas ||--o{ adjuntos_consulta : "contiene (CASCADE)"
```

### Catálogo de Tablas en `hce_medpro`

| Tabla | Clave Primaria | Claves Foráneas | Índices y Restricciones Clave | Notas de Diseño |
| :--- | :--- | :--- | :--- | :--- |
| `usuarios` | `id` (UUID) | — | `UNIQUE(cedula)`, `UNIQUE(correo)`, `idx_usr_correo_activo`, `idx_usr_rol` | Contraseña en bcrypt (factor 12). Control de intentos fallidos y bloqueo temporal. |
| `refresh_tokens` | `id` (UUID) | `id_usuario → usuarios.id` (`CASCADE`) | `idx_rt_usuario_vigente` | Almacena `token_hash` (bcrypt), `ip_origen`, `user_agent`, `usado`, `revocado`, `expira_en`. |
| `pacientes` | `id` (UUID) | — | `UNIQUE(nro_expediente)`, `UNIQUE(cedula_identidad)`, `idx_pac_nombre_completo`, `idx_pac_fulltext` (GIN `pg_trgm`) | `edad` y `nombre_completo` son propiedades calculadas (nunca almacenadas). Soft delete con `activo`. |
| `consultas` | `id` (UUID) | `id_paciente → pacientes.id` (`RESTRICT`)<br>`id_medico → usuarios.id` (`RESTRICT`) | `idx_cons_paciente`, `idx_cons_fecha` | Tabla raíz de consultas. Almacena `especialidad`, `tipo_consulta`, `motivo_consulta`, `informe_generado`, `informe_firmado`. |
| `consultas_mastologia` | `id` (UUID) | `id_consulta → consultas.id` (`CASCADE`, `UNIQUE`) | `uq_mast_consulta` | Antecedentes gineco-oncológicos, `mastograma_data` (JSONB), `eco_mamario`, `mamografia`, BI-RADS bilateral, TNM, IHQ (JSONB), voz (`notas_dictado`, `transcripcion_ia`). |
| `consultas_cirugia_general` | `id` (UUID) | `id_consulta → consultas.id` (`CASCADE`, `UNIQUE`) | `uq_cir_consulta` | Vitales, IMC calculado, `asa`, `charlson_score` / `comorbilidades` (JSONB), `antecedentes` (JSONB), `examen_abdominal` (JSONB), `estudios_complementarios` (JSONB), procedimiento, `consentimiento_firmado`. |
| `consultas_ginecologia_obstetricia` | `id` (UUID) | `id_consulta → consultas.id` (`CASCADE`, `UNIQUE`) | `UNIQUE(id_consulta)` | `antecedentes_personales` (JSONB), `preferencia_abordaje_quirurgico`, `hl7_fhir_compatible`, fórmula obstétrica, VPH/citología, `examen_mamario` (JSONB), `examen_pelvico` (JSONB), `ecografia` y `estudios_complementarios` (JSONB), `orads_mr_score`, `figo_*`. |
| `estudios_dicom` | `id` (UUID) | `id_consulta → consultas.id` (`CASCADE`) | `idx` en `id_consulta` y `orthanc_study_id` | Enlaza estudios del servidor Orthanc (`orthanc_study_id`, `study_instance_uid`, `modalidad`) con una consulta clínica. |
| `adjuntos_consulta` | `id` (UUID) | `id_consulta → consultas.id` (`CASCADE`)<br>`id_medico → usuarios.id` (`RESTRICT`) | `idx_adj_consulta`, `idx_adj_medico` | Almacena binarios on-premise (`archivo_bin` `LargeBinary`), `checksum_sha256`, `categoria`, `metadatos_clinicos` (JSONB), `activo` (soft delete). |
| `audit_logs` | `id` (UUID) | `id_usuario → usuarios.id` (`SET NULL`) | `idx_audit_usuario_tiempo`, `idx_audit_recurso_id`, `idx_audit_accion_tiempo` | Bitácora **append-only** (sin `TimestampMixin.updated_at`). Registra quién, qué, cuándo, IP, User-Agent, éxito/error y `metadatos` JSONB. |

### Historial de Migraciones Alembic

1. `001_initial_schema`: Esquema base (`usuarios`, `refresh_tokens`, `pacientes`, `consultas`, `consultas_mastologia`, `consultas_cirugia_general`, `estudios_dicom`, `audit_logs`).
2. `002_ginecologia_obstetricia`: Extiende ENUMs (`especialidad_enum`, `rol_usuario_enum`, `accion_audit_enum`, `recurso_audit_enum`), crea `consultas_ginecologia_obstetricia` y `adjuntos_consulta`.
3. `003_voice_transcription`: Añade `DICTADO_TRANSCRITO` al audit enum y columnas `notas_dictado` + `transcripcion_ia` a Mastología y Cirugía.
4. `e02cbb985519`: Estado civil en pacientes y teléfono opcional.
5. `004_cirugia_nuevos_campos`: Añade `enfermedad_actual`, `antecedentes`, `estudios_complementarios` e `informacion_adicional` en Cirugía.
6. `005_mastologia_nuevos_campos`: Añade `enfermedad_actual`, `eco_mamario`, `mamografia` y `nota_adicional_birads` en Mastología.
7. `006_mastologia_ant_fam`: Reemplaza `antecedentes_familiares_cancer` por 3 campos booleanos/texto estructurados y elimina `diagnosticos` en Mastología.
8. *Ajuste DDL directo (Fase 4.19)*: Columna `estudios_complementarios JSONB` añadida a `consultas_ginecologia_obstetricia`.

---

## 4. Seguridad, Control de Acceso (RBAC) y Auditoría

### Mecanismos de Protección de Red y HTTP
- **TLS / HTTPS obligatorio:** Nginx redirige HTTP (`80`) a HTTPS (`443`) con `TLSv1.2` y `TLSv1.3` y cifrados `ECDHE/DHE AES256-GCM-SHA384`.
- **Headers de Seguridad (`SecurityHeadersMiddleware` + Nginx):**
  - `Strict-Transport-Security: max-age=31536000; includeSubDomains`
  - `X-Frame-Options: SAMEORIGIN` (permite embeber OHIF Viewer en el mismo origen, bloquea clickjacking externo)
  - `X-Content-Type-Options: nosniff`
  - `X-XSS-Protection: 1; mode=block`
  - `Referrer-Policy: strict-origin-when-cross-origin`
  - `Permissions-Policy: camera=(), microphone=(), geolocation=(), payment=()` (Nota: el dictado por voz en frontend usa `navigator.mediaDevices.getUserMedia` en contexto del documento principal; el middleware Backend aplica este header en respuestas API).
  - `Content-Security-Policy`: `default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: blob:; frame-src 'self'; connect-src 'self';`
- **CORS y Trusted Hosts:** Configurados desde `.env` (`ALLOWED_ORIGINS`, `ALLOWED_HOSTS`).
- **Documentación Swagger/OpenAPI:** Oculta en producción (`docs_url=None` cuando `DEBUG=false`).

### Autenticación, Tokens y Criptografía (`app/utils/security.py`)
- **Contraseñas:** Hash `bcrypt` con factor de costo **12** (`pwd_context`). Verificación en tiempo constante contra timing attacks.
- **Access Token (JWT HS256):** Vigencia de **480 minutos (8 horas = 1 turno médico)**. Incluye `sub` (UUID usuario), `rol`, `correo`, `exp`, `iat`, `type="access"` y `jti` (16 bytes hex).
- **Refresh Token Rotativo:** Token opaco de 64 bytes (`secrets.token_urlsafe(64)`) válido por **30 días**, almacenado exclusivamente como **hash bcrypt** en `refresh_tokens`. Al usar `/auth/refresh`, el token anterior se marca `usado=True` y se emite uno nuevo. En `/auth/logout` o cambio de contraseña se marca `revocado=True`.
- **Autenticación por Query Param (`get_current_user_from_request`):** Utilizada únicamente en endpoints consumidos por etiquetas HTML o descargas directas del navegador (`GET /adjuntos/{id}`, `GET /adjuntos/{id}/preview`, `GET /reportes/...`) que aceptan `Authorization: Bearer <jwt>` o `?token=<jwt>`.
- **Cifrado de Datos Sensibles:** Utilidades `encrypt_data` / `decrypt_data` basadas en **AES-256 (Fernet)** usando `ENCRYPTION_KEY`.
- **Protección contra Fuerza Bruta:** Al alcanzar **5 intentos fallidos consecutivos**, la cuenta se bloquea automáticamente (`bloqueado=True`) por **30 minutos** (`HTTP 423 Locked`), o hasta desbloqueo manual por `ARQUITECTO_SISTEMA`.

### Matriz de Permisos por Rol (RBAC)

Roles válidos (`ROLES_VALIDOS`): `ARQUITECTO_SISTEMA`, `MEDICO_MASTOLOGIA`, `MEDICO_CIRUGIA`, `MEDICO_GINECO_OBSTETRICIA`, `ENFERMERIA`, `LECTURA`.

| Recurso / Operación | `ARQUITECTO_SISTEMA` | `MEDICO_MASTOLOGIA` | `MEDICO_CIRUGIA` | `MEDICO_GINECO_OBSTETRICIA` | `ENFERMERIA` | `LECTURA` |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: |
| Gestión Usuarios y Audit Log (`/admin/*`) | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Crear / Actualizar Pacientes (`/pacientes/`) | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| Desactivar Paciente (soft delete) | ✅ | ❌ | ❌ | ❌ | ❌ | ❌ |
| Consultar Pacientes / Historial | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Crear / Editar / Firmar / Reabrir Mastología | ✅ | ✅ | ❌ | ❌ | ❌ | ❌ |
| Crear / Editar / Firmar Cirugía General | ✅ | ❌ | ✅ | ❌ | ❌ | ❌ |
| Crear / Editar / Firmar Ginecología | ✅ | ❌ | ❌ | ✅ | ❌ | ❌ |
| Ver Consultas y Descargar Reportes PDF | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Subir / Editar / Eliminar Adjuntos | ✅ | ✅ | ✅ | ✅ | ❌ | ❌ |
| Asociar Estudio DICOM PACS a Consulta | ✅ | ✅ | ✅ | ❌ *(no incluido en router `pacs.py`)* | ❌ | ❌ |
| Consultar PACS / Visor OHIF / Previews | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |
| Dictado por Voz Whisper (`/voice/*`) | ✅ | ✅ | ✅ | ✅ | ✅ | ✅ |

### Bitácora de Auditoría (`audit_logs`)
Registro inmutable (`append-only`) invocado mediante `registrar_evento` y `registrar_evento_critico`:
- **Acciones registradas (`AccionAudit`):** `LOGIN_OK`, `LOGIN_FALLIDO`, `LOGOUT`, `TOKEN_RENOVADO`, `CUENTA_BLOQUEADA`, `PACIENTE_CREADO`, `PACIENTE_CONSULTADO`, `PACIENTE_ACTUALIZADO`, `PACIENTE_DESACTIVADO`, `CONSULTA_CREADA`, `CONSULTA_ACTUALIZADA`, `CONSULTA_FIRMADA`, `DICOM_CONSULTADO`, `DICOM_ASOCIADO`, `INFORME_GENERADO`, `INFORME_DESCARGADO`, `ADJUNTO_CREADO`, `ADJUNTO_DESCARGADO`, `ADJUNTO_ELIMINADO`, `DICTADO_TRANSCRITO`, `USUARIO_CREADO`, `USUARIO_MODIFICADO`, `USUARIO_DESBLOQUEADO`, `USUARIO_DESACTIVADO`.

---

## 5. Especificación Detallada por Módulo (Campos, Validaciones e Interactividad)

### 5.1 Autenticación y Administración

- **Rutas API:**
  - `POST /api/v1/auth/login` (`LoginRequest` → `TokenResponse`)
  - `POST /api/v1/auth/refresh` (`RefreshRequest` → `TokenResponse`)
  - `POST /api/v1/auth/logout` (`RefreshRequest` → `MensajeResponse`)
  - `POST /api/v1/auth/cambiar-contrasena` (`CambiarPasswordRequest`)
  - `GET /api/v1/auth/yo` (`UsuarioResponse`)
  - `POST /api/v1/admin/usuarios`, `GET /api/v1/admin/usuarios`, `PUT /api/v1/admin/usuarios/{id}`, `PATCH .../desactivar`, `PATCH .../desbloquear`, `GET /api/v1/admin/audit-log`
- **Validaciones (`schemas/auth.py`):**
  - `LoginRequest`: `correo` (`EmailStr`), `password` (8–100 chars).
  - `CambiarPasswordRequest` y `UsuarioCreate`: contraseña nueva de **mínimo 10 caracteres**, al menos **1 mayúscula**, **1 dígito** y **1 carácter especial** (`!@#$%^&*(),.?":{}|<>-_+`). No permite reutilizar la contraseña actual.
  - `UsuarioCreate`: `cedula` (`^[A-Z0-9\-\.]+$`, 4–25), `nombres`/`apellidos` (`^[a-zA-ZáéíóúÁÉÍÓÚñÑüÜ\s\-']+$`, normalizados `.title()`).
  - Auto-desactivación bloqueada en `/admin/usuarios/{id}/desactivar` (`HTTP 400`).
- **Interactividad Frontend:**
  - `LoginPage.tsx`: Toggle de visibilidad de contraseña (`Eye`/`EyeOff`), manejo de errores inline (intentos restantes o cuenta bloqueada).
  - `ApiClient` (`services/api.ts`): Interceptor automático ante `HTTP 401` que ejecuta `/auth/refresh` con promesa compartida (`this.refreshing`) para evitar condiciones de carrera si varias peticiones fallan a la vez, reintentando la petición original o limpiando sesión.
  - `Header.tsx`: Selector de tema claro/oscuro (`themeStore`), badge del rol clínico del usuario, cierre de sesión.
  - `DashboardPage.tsx`: Tarjetas de acceso directo a Pacientes, Mastología, Cirugía General, Ginecología y Obstetricia, PACS/Imágenes, Reportes y Agenda.

---

### 5.2 Pacientes y Expediente Único

- **Rutas API (`/api/v1/pacientes`):**
  - `POST /` — Crea paciente y genera `nro_expediente` (`EXP-YYYY-NNNN`).
  - `GET /` — Búsqueda paginada (`q`, `busqueda`, `pagina`, `por_pagina`, `limit`, `solo_activos`).
  - `GET /verificar-cedula/{cedula}` — Verificación de unicidad en tiempo real.
  - `GET /{id_paciente}`, `PUT /{id_paciente}`, `PATCH /{id_paciente}/desactivar`, `GET /{id_paciente}/historial`.
- **Campos y Validaciones (`schemas/paciente.py` y `NuevoPacientePage.tsx`):**

| Campo | Tipo / Formato | Requerido | Validación Backend & Frontend |
| :--- | :--- | :---: | :--- |
| `tipo_documento` | Enum (`CC`, `CE`, `PA`, `RC`, `TI`) | Sí | Frontend envía `'CC'` por defecto. |
| `cedula_identidad` | String (4–25) | Sí | Regex `^[A-Z0-9\-\.]+$`. Unicidad normalizando puntos/guiones (`HTTP 409` con ficha si existe). Frontend auto-formatea dígitos con separador de miles `.` y envía solo dígitos. |
| `nombres`, `apellidos` | String (2–100) | Sí | Solo letras/acentos/guion/apóstrofe. Frontend fuerza MAYÚSCULAS; backend normaliza `.title()`. |
| `fecha_nacimiento` | Date (`YYYY-MM-DD`) | Sí | Debe ser anterior a hoy; edad calculada ≤ 130 años. |
| `sexo` | Enum (`F`, `M`, `Otro`) | Sí | Requerido en UI y schema. |
| `estado_civil` | String (30) | Sí (UI) / Opc (DB) | Opciones: `Soltero/a`, `Casado/a`, `Divorciado/a`, `Viudo/a`, `Unión Libre`. |
| `ocupacion` | String (150) | Sí (UI) / Opc (DB) | Texto libre obligatorio en formulario web. |
| `telefono`, `telefono_alt` | String (7–25) | Opc | Validador backend remueve `[\s\-\(\)\+\.]` y exige dígitos. Frontend formatea `04XX-XXXX.XXX`. |
| `correo` | EmailStr | Opc | Formato email válido; frontend pasa a minúsculas. |
| `grupo_sanguineo` | Literal (`A+`..`O-`) | Opc | Selector de 8 grupos ABO/Rh. |
| `regimen` | Enum (`Contributivo`, `Subsidiado`, `Particular`, `Otro`) | Sí | Default `Particular`. |
| `direccion`, `eps`, `observaciones` | String / Text | Opc | `direccion` ≤300, `eps` ≤200, `observaciones` ≤2000. |

- **Interactividad Frontend:**
  - **Buscador Inteligente (`PacientesPage.tsx`):** Debounce de 250 ms, botón limpiar (`X`), spinner de carga. En backend busca simultáneamente insensible a acentos (`unaccent`), orden invertido de nombres (`"María Salazar"` / `"Salazar María"`), cédula con o sin puntos, y expediente con o sin guiones.
  - **Detección Anticolisión de Cédula (`NuevoPacientePage.tsx`):** Debounce en segundo plano (400 ms) + verificación inmediata en `onBlur` (al pasar al siguiente campo). Si ya existe, despliega un **Modal de Alerta Crítica** con borde rojo, `backdrop-blur`, datos del expediente existente, botón para abrir el expediente o limpiar/corregir la cédula, y bloquea el botón de guardado.
  - **Timeline Longitudinal (`PacienteDetallePage.tsx`):** Agrega en paralelo consultas de Mastología, Cirugía General, Ginecología y estudios DICOM desde Orthanc; filtros por especialidad/PACS; alertas destacadas si hay antecedentes oncológicos familiares positivos y tarjeta resumen de última evaluación mamaria (BI-RADS, Estadio, Eco/Mamografía).

---

### 5.3 Mastología

- **Rutas API (`/api/v1/consultas/mastologia`):** `POST /`, `GET /{id_consulta}`, `PUT /{id_consulta}`, `POST /{id_consulta}/reabrir`, `POST /{id_consulta}/firmar`, `GET /paciente/{id_paciente}`.
- **Organización del Wizard (`ConsultaMastologiaPage.tsx` — 3 Pasos + Modo Edición):**
  1. **Paso 1 — Motivo & Antecedentes:** Tipo (`Primera Vez`, `Control`, `Urgencia`, `Seguimiento`, `Preoperatorio`, `Postoperatorio`), Fecha, Motivo Detallado (*dictable*, mín. 10 chars), Enfermedad Actual (*dictable*), Antecedentes Gineco-Obstétricos (`menarquia` 8–20, `gesta`/`para`/`abortos`/`cesareas` 0–20, `menopausia` + `edad_menopausia` 35–70, `lactancia` + `meses_lactancia` 0–120, `uso_anticonceptivos` + `tipo_anticonceptivo`, `terapia_hormonal`), Antecedentes Familiares Oncológicos (`cancer_mama_familiar`, `parentesco_edad_cancer_mama` *dictable*, `cancer_ovario_pancreas_prostata_familiar`).
  2. **Paso 2 — Examen Físico & Estudios:**
     - **Mastograma Interactivo (`Mastograma.tsx`):** Selector bilateral (`Mama Derecha` / `Mama Izquierda`), SVG anatómico con 5 zonas clicables (`CSE`, `CSI`, `CII`, `CIE`, `retroareolar`), editor por cuadrante (`tipo` de hallazgo: Nódulo, Quiste, Masa, Calcificaciones, Distorsión arquitectural, Engrosamiento focal; `tamano_cm`), campo `observacion_adicional` independiente por cada mama.
     - **Estudios Complementarios:** `eco_mamario` (*dictable*) y `mamografia` (*dictable*).
  3. **Paso 3 — Estadificación & Plan:**
     - **BI-RADS Bilateral (ACR):** Categorías `0, 1, 2, 3, 4A, 4B, 4C, 5, 6` por mama, `justificacion_birads` y `nota_adicional_birads` (*dictables*).
     - **TNM Clínico (AJCC 8va Edición):** Selectores `tnm_t` (`T0`..`T4d`), `tnm_n` (`N0`..`N3c`), `tnm_m` (`M0`, `M1`) con cálculo instantáneo de `estadio_clinico`.
     - **Inmunohistoquímica (IHQ):** `RE` (Positivo/Negativo + `%`), `RP` (Positivo/Negativo + `%`), `HER2/neu` (`0`, `1+`, `2+` con selector `FISH` Amplificado/No amplificado, `3+`), `ki67` (`%`), `grado_histologico` (`GI`, `GII`, `GIII`) con cálculo en vivo del subtipo molecular (`Luminal A`, `Luminal B HER2-`, `Luminal B HER2+`, `HER2 enriquecido`, `Triple Negativo`).
     - **Plan:** `plan_manejo` (*dictable*) y `proxima_cita_dias` (1–730).
- **Validaciones y Motores Clínicos (`clinical_services.py`):**
  - **BI-RADS 4A, 4B, 4C, 5 o 6:** Requieren obligatoriamente `justificacion_birads` en frontend antes de guardar. En backend, `evaluar_birads_bilateral` aplica la regla de **predominio de la categoría de mayor urgencia clínica** (`0 > 5 > 4C > 4B > 4A > 3 > 2 > 1/6`).
  - **TNM (`calcular_estadio_tnm`):** Implementa reglas AJCC 8va edición para Estadio `0` hasta `IV`.
  - **Modo Edición y Reapertura:** Mastología soporta edición vía `PUT` mientras esté en borrador y un botón **"Reabrir para Modificar"** (`POST .../reabrir`) que cambia `informe_firmado = False` auditando la acción.

---

### 5.4 Cirugía General

- **Rutas API (`/api/v1/consultas/cirugia`):** `POST /`, `GET /{id_consulta}`, `PUT /{id_consulta}`, `POST /{id_consulta}/firmar`, `GET /paciente/{id_paciente}`.
- **Organización del Wizard (`ConsultaCirugiaPage.tsx` — 4 Pasos):**
  1. **Paso 1 — Motivo & Antecedentes:** Tipo de consulta, Fecha, `motivo_consulta` (*dictable*, ≥10 chars), `enfermedad_actual` (*dictable*), Antecedentes estructurados (`antecedentes` JSONB):
     - *2.1 Patológicos:* Checkboxes (`HTA`, `DM`, `Cardiopatías`, `Asma/EPOC`, `Enfermedad Renal`, `otras`), `cirugias_previas` (*dictable*), alergias medicamentosas/otras, transfusiones (Sí/No + reacciones), `medicacion_actual` (*dictable*).
     - *2.2 No Patológicos:* Tabaco, Alcohol, Drogas (Sí/No + frecuencia/detalle).
     - *2.3 Familiares:* Cardiovasculares/HTA, Diabetes/Endocrinopatías, Oncológicos, Otros.
  2. **Paso 2 — Examen Físico & ASA:**
     - **Signos Vitales y Antropometría:** `presion_arterial` (`^\d{2,3}\/\d{2,3}$`), `frecuencia_cardiaca` (30–250), `frecuencia_respiratoria` (8–50), `temperatura` (34–42 °C), `saturacion_o2` (50–100%), `peso_kg` (2–500), `talla_cm` (30–250) + **IMC calculado automáticamente** tanto en frontend como propiedad `@property imc` en backend.
     - **Escala ASA (`ASA I`–`ASA VI`):** Selector con código de color por riesgo; `justificacion_asa` (*dictable*).
     - **Examen Físico Abdominal (`examen_abdominal` JSONB):** Inspección, ruidos hidroaéreos (`Normales`, `Aumentados`, `Disminuidos`, `Ausentes`), palpación superficial/profunda, selector interactivo de 9 cuadrantes dolorosos, 7 signos peritoneales (`Murphy`, `McBurney`, `Blumberg`, `Rovsing`, `Psoas`, `Obturador`, `Giordano`), hepatomegalia, esplenomegalia y ascitis.
  3. **Paso 3 — Evaluación Quirúrgica:**
     - **Estudios Complementarios (`estudios_complementarios` JSONB):** 3 campos *dictables* (`estudios_imagenologia`, `hallazgos_imagen_directa`, `pruebas_examenes_especiales`).
     - **Procedimiento Planeado:** `procedimiento_planeado`, `tecnica_anestesia` (`General`, `Regional`, `Local`, `Sedacion`), `tiempo_quirurgico_min` (5–720), checkbox **Consentimiento Informado Firmado (`consentimiento_firmado`)**.
  4. **Paso 4 — Diagnóstico & Plan:** Diagnósticos CIE-10 (gestor dinámico con marca de diagnóstico Principal), `plan_manejo` (*dictable*), `proxima_cita_dias`, `informacion_adicional` (*dictable*).
- **Validaciones y Motores Clínicos:**
  - **Consentimiento Informado:** El frontend **bloquea el guardado** (`disabled={!consentimiento}` y error explícito) si no se marca el consentimiento informado.
  - **ASA IV–V (Alto Riesgo):** Bloqueo en frontend si falta `justificacion_asa`.
  - **Índice de Charlson (`calcular_charlson` en backend):** Ponderación de 19 comorbilidades (`peso` 1, 2, 3 o 6) + 1 punto por cada década sobre los 40 años, devolviendo mortalidad estimada a 10 años (`12%` a `>85%`).

---

### 5.5 Ginecología y Obstetricia

- **Rutas API (`/api/v1/consultas/ginecologia`):** `POST /`, `GET /{id_consulta}`, `PUT /{id_consulta}`, `POST /{id_consulta}/firmar`, `GET /paciente/{id_paciente}`.
- **Organización del Wizard (`ConsultaGinecologiaPage.tsx` — 4 Pasos):**
  1. **Paso 1 — Motivo & Vitales:** Tipo (`Primera Vez`, `Control`, `Urgencia`, `Seguimiento`, `Control Prenatal`, `Control Postparto`, `Citologia`), Fecha, `motivo_consulta` (*dictable*, ≥10 chars), `enfermedad_actual` (*dictable*), Signos Vitales (`pa_sistolica` 60–250, `pa_diastolica` 30–150, `frecuencia_cardiaca` 30–220, `estado_general`, `peso_kg`, `talla_cm`) con **IMC en vivo**.
  2. **Paso 2 — Gineco-Obstétricos e Informática Médica:**
     - **Bloque 1 — Antecedentes Personales, Quirúrgicos e Informática Médica (`antecedentes_personales` JSONB + HL7/FHIR R4):**
       - `patologias_cronicas_relevantes` (*dictable*)
       - `alergias`: Toggle `[Niega Alergias]` / `[Sí presenta Alergias]` + `detalle` condicional (*dictable*, validado si selecciona Sí)
       - `quirurgicos_pelvicos_abdominales` (*dictable*)
       - `riesgo_adherencial_estimado`: Triada `[Bajo]` / `[Moderado]` / `[Alto]`
       - `preferencia_abordaje_quirurgico`: `v-NOTES` (Evidencia SEGO 2026), `Laparoscopia`, `Cirugía Robótica`, `Minilaparotomía`
       - `procedimientos_previos` (*dictable*)
       - Badge e indicador `hl7_fhir_compatible=true` (recursos FHIR R4 `Condition`, `AllergyIntolerance`, `Procedure`).
     - **Bloque 2 — Fórmula Obstétrica, Menstruación, Anticoncepción y VPH:** `gesta`, `para`, `abortos`, `cesareas`, `hijos_vivos` (0–25); `menarquia` (8–20), `ciclos_menstruales`, `fum`; `metodo_anticonceptivo` (`Implante subdérmico`, `DIU`, `Otro`) + `anticonceptivo_detalle`; `vacunacion_vph` (Sí/No + `dosis_vph` 0–3); `citologia_vph_fecha`, `citologia_vph_hallazgo`.
  3. **Paso 3 — Examen Pélvico, Mastograma y O-RADS/FIGO:**
     - **Diagrama Pélvico Anatómico Interactivo (`PelvisDiagrama.tsx`):** SVG de alta fidelidad (`viewBox 800x560`) con cuadrícula milimétrica, degradados volumétricos y **8 zonas clicables** (`anexo_der`, `anexo_izq`, `uterino`, `endometrio`, `fondo_saco`, `cervix`, `vagina`, `genitales_ext`). Incluye **3 modos de zoom** (`Vista Completa`, `Pelvis Interna`, `Genitales y Canal Vaginal`), pines pulsantes con conteo de hallazgos, presets clínicos rápidos por órgano, selector de severidad (`Leve`, `Moderado`, `Severo`), tamaño en mm y descripción *dictable* con Whisper.
     - **Mastograma Interactivo (`Mastograma.tsx`):** Idéntico a Mastología, con anotación por cuadrantes y observación adicional por mama (`examen_mamario` JSONB).
     - **O-RADS MR Score (1–5) & FIGO:** Botones de riesgo `O-RADS 1` a `5` con alerta de conducta automática (`4`–`5` remisión oncológica urgente), invasión miometrial FIGO (`<50`, `>50`), invasión estromal cervical (`Sí`/`No`) y compatibilidad DICOM.
  4. **Paso 4 — Estudios Complementarios, Diagnóstico CIE-10 y Plan:**
     - **Estudios Complementarios y Exámenes Especiales (`estudios_complementarios` JSONB):** Botones multi-selección para 6 modalidades (`Ecografía`, `Ecografía Doppler`, `Resonancia magnética`, `Tomografía computarizada`, `Mamografía`, `Histerosalpingografía (HSG)`), `descripcion_hallazgos` (*dictable*) y `fecha_estudios`.
     - **Diagnósticos CIE-10**, `plan_manejo` (*dictable*) y `proxima_cita_dias`.
- **Motores Clínicos (`clinical_services.py`):** `calcular_edad_gestacional` (Regla de Naegele: `FPP = FUM + 280 días`, cálculo de trimestre 1–3 y término ≥37 sem), `evaluar_orads`, `calcular_imc` (clasificación OMS), `evaluar_figo_endometrio`.

---

### 5.6 Subsistema PACS / DICOM y Visor OHIF

- **Rutas API (`/api/v1/pacs`):**
  - `GET /health`: Estado, versión, AET y disco de Orthanc.
  - `GET /estudios/{cedula}`: Busca estudios en Orthanc donde `PatientID == cedula_identidad`. Audita `DICOM_CONSULTADO`.
  - `POST /consultas/{id_consulta}/asociar`: Vincula un `orthanc_study_id` a una consulta en `estudios_dicom` (previene duplicados con `HTTP 409`). Audita `DICOM_ASOCIADO`.
  - `GET /consultas/{id_consulta}/estudios`: Lista estudios DICOM vinculados a la consulta.
  - `GET /viewer/{orthanc_study_id}` y `GET /viewer/comparar?study_instance_uids=...`: Generan URLs hacia OHIF Viewer (incluyendo comparación multi-estudio lado a lado).
- **Integración Frontend (`OhifViewer.tsx`):** Embebe `/viewer/` en un `<iframe>` full-screen bajo Nginx (`SAMEORIGIN`), conectado por `ohif/app-config.js` a `/pacs/dicom-web` (QIDO-RS / WADO-RS) y `/pacs/wado` con hotkeys diagnósticos (`ArrowRight/Left`, `r`, `h`, `v`, `Space`, `i`, `Escape`).

---

### 5.7 Subsistema de Adjuntos Clínicos

- **Rutas API (`/api/v1/adjuntos`):**
  - `POST /consultas/{id_consulta}` (multipart `FormData`)
  - `GET /consultas/{id_consulta}` (lista metadatos sin binario)
  - `GET /{id_adjunto}` (descarga con `Content-Disposition: attachment`)
  - `GET /{id_adjunto}/preview` (visualización inline `Content-Disposition: inline`)
  - `PATCH /{id_adjunto}` (solo metadatos/categoría)
  - `DELETE /{id_adjunto}` (soft delete `activo=False`)
- **Reglas y Validaciones:**
  - **Inmutabilidad:** Bloquea subida, edición y eliminación (`HTTP 409`) si `consulta.informe_firmado == True`.
  - **Cuotas y Formatos (`config.py`):** Máximo **25 MB** por archivo (`HTTP 413`), máximo **20 adjuntos** activos por consulta (`HTTP 409`). MIMEs permitidos: `image/png`, `image/jpeg`, `image/webp`, `application/pdf`, `image/dicom`.
  - **Categorías (9):** `imagenologia`, `fotografia_clinica`, `colposcopia`, `ecografia`, `radiografia`, `documento`, `firma_consentimiento`, `laboratorio`, `otro`.
  - **Integridad:** Cálculo de `checksum_sha256` al guardar en `archivo_bin` (`LargeBinary` en PostgreSQL).
- **Interactividad Frontend:**
  - `AdjuntosUploader.tsx`: Drag & Drop + selector de archivo, selector de categoría predeterminada según especialidad, descripción opcional.
  - `AdjuntosGrid.tsx` y `AdjuntoPreviewModal.tsx`: Grilla de miniaturas con inyección de `?token=<JWT>` para carga directa en `<img>` e `<iframe>` PDF, modal de vista previa, descarga y borrado lógico.

---

### 5.8 Subsistema de Voz y Transcripción ASR (Whisper)

- **Rutas API (`/api/v1/voice`):**
  - `POST /transcribir`: Valida MIME `audio/*`, envía el audio como multipart `audio_file` a `http://whisper:9000/asr` con `task=transcribe`, `language=es`, `output=json`, `encode=true` (timeout 120s). Audita `DICTADO_TRANSCRITO`.
  - `POST /extraer`: Endpoint preparado (`extraer_datos_clinicos` actualmente devuelve stub `{}` para futura integración con SLM/LLM local).
- **Interactividad Frontend (`DictableField.tsx` y `voiceStore.ts`):**
  - Grabación nativa del navegador mediante `MediaRecorder` (`audio/webm` / `wav`).
  - **Visualizador de Audio en Vivo:** Utiliza Web Audio API (`AudioContext` + `AnalyserNode`) para animar un mini-ecualizador reactivo de 3 barras y contador de tiempo en segundos mientras el médico dicta.
  - **Modo Inserción `append` inteligente:** Concatena el texto transcrito conservando el contenido previo escrito por teclado, con estado visual de confirmación (`Añadido`).
  - **Legibilidad Garantizada:** Clase `.dictable-textarea` en `index.css` y `DictableField.tsx` con texto y cursor en blanco puro (`#ffffff`) para lectura cómoda sobre fondos oscuros al alternar entre dictado y teclado.

---

### 5.9 Reportes PDF y Cierre Clínico (Firma Digital)

- **Generación de Informes (`routers/reportes.py`):**
  - `GET /api/v1/reportes/mastologia/{id_consulta}`
  - `GET /api/v1/reportes/cirugia/{id_consulta}`
  - `GET /api/v1/reportes/ginecologia/{id_consulta}`
  - `GET /api/v1/reportes/paciente/{id_paciente}` (resumen cronológico completo del expediente)
  - Motor: **WeasyPrint** (HTML5 + CSS médico con fallback a HTML UTF-8 si falla la librería nativa). Autenticación por header o `?token=`. Audita cada descarga (`INFORME_GENERADO` / `INFORME_DESCARGADO`).
- **Cierre y Firma Digital (`ConsultaDetallePage.tsx`):**
  - Al finalizar una consulta queda en estado **Borrador** (`informe_firmado=False`).
  - En la vista de detalle, el sistema pre-genera un borrador editable del informe final y exige `confirmacion: true` (`FirmarInformeRequest`, mín. 50 chars) para ejecutar `POST .../firmar`.
  - **Efecto de la Firma:** Cierra la consulta (`informe_firmado=True`), bloquea edición (`PUT`), bloquea carga/borrado de adjuntos y registra `CONSULTA_FIRMADA` en `audit_logs`. En **Mastología**, el especialista o arquitecto dispone de la acción explícita `Reabrir para Modificar` (`POST .../reabrir`) para volver a estado editable.

---

## 6. Flujos Operativos y Clínicos End-to-End

### Flujo 1: Autenticación y Gestión de Sesión

```mermaid
sequenceDiagram
    participant U as Médico / Usuario
    participant FE as Frontend (authStore + api.ts)
    participant BE as Backend (/auth)
    participant DB as PostgreSQL (usuarios, refresh_tokens, audit_logs)

    U->>FE: Ingresa correo y contraseña
    FE->>BE: POST /api/v1/auth/login
    BE->>DB: Verifica usuario activo, bloqueo y bcrypt(password)
    alt 5 intentos fallidos
        BE->>DB: bloqueado=True (+30 min) + AuditLog(CUENTA_BLOQUEADA)
        BE-->>FE: HTTP 423 Locked
    else Credenciales válidas
        BE->>DB: Reset intentos_fallidos, guarda RefreshToken hash + AuditLog(LOGIN_OK)
        BE-->>FE: access_token (8h) + refresh_token (30d)
        FE->>FE: Almacena sesión y redirige a /dashboard
    end
    Note over FE,BE: Si una petición recibe HTTP 401, ApiClient ejecuta POST /auth/refresh con rotación automática
```

### Flujo 2: Alta de Paciente con Prevención de Duplicados y Atención Clínica

```mermaid
flowchart TD
    A["PacientesPage (Buscador en tiempo real / unaccent)"] --> B["Clic en '+ Nuevo Paciente'"]
    B --> C["NuevoPacientePage: Ingresa Nombres, Apellidos, Cédula"]
    C -->|"onBlur / debounce 400ms"| D["GET /pacientes/verificar-cedula/{limpia}"]
    D -->|"existe = true"| E["Modal Crítico Rojo: ¡Paciente ya existe! + Bloqueo Submit"]
    E -->|"Abrir Expediente"| F["PacienteDetallePage (/pacientes/:id)"]
    D -->|"existe = false"| G["Completa datos + POST /pacientes/ -> Genera EXP-YYYY-NNNN"]
    G --> H["SeleccionarEspecialidadPage: Elige Especialidad y Tipo"]
    H --> I1["Wizard Mastología (3 pasos)"]
    H --> I2["Wizard Cirugía General (4 pasos)"]
    H --> I3["Wizard Ginecología (4 pasos)"]
    I1 & I2 & I3 -->|"DictableField -> POST /voice/transcribir -> Whisper :9000"| I_Voz["Texto insertado en campo"]
    I1 & I2 & I3 -->|"POST /consultas/{esp}/ (Transacción atómica Capa 2 + Capa 3)"| F
    F -->|"Timeline unificado"| J["ConsultaDetallePage"]
    J --> K["Subir Adjuntos (POST /adjuntos/consultas/:id)"]
    J --> L["Ver/Asociar DICOM en OHIF (/viewer/)"]
    J --> M["Firmar Informe (POST .../firmar -> Inmutable)"]
    M --> N["Descargar PDF Oficial (GET /reportes/{esp}/{id}?token=...)"]
```

---

## 7. Respaldos, Retención y Operación

- **Política de Cero Borrado Físico:** Ni usuarios, ni pacientes, ni consultas, ni adjuntos ni bitácoras se eliminan físicamente (`activo=False` para soft delete; `audit_logs` es estrictamente append-only).
- **Respaldo Automatizado (`scripts/backup.sh` en contenedor `hce-backup`):**
  - Frecuencia: Dos veces al día (`02:00` y `14:00`) vía `crond`.
  - Artefactos generados en `./database/backups/`:
    1. `db_hce_<timestamp>.backup`: `pg_dump -F c` de la base de datos clínica `hce_medpro` (incluye binarios de adjuntos).
    2. `db_orthanc_<timestamp>.backup`: `pg_dump -F c` de `orthanc_db` (índice PACS).
    3. `orthanc_files_<timestamp>.tar.gz`: Archivo comprimido de los estudios DICOM físicos en `/orthanc-data`.
  - **Retención:** Elimina automáticamente respaldos con antigüedad superior a `BACKUP_RETENTION_DAYS` (por defecto **90 días**).
