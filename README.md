# 🏥 HCE-MedPro — Sistema de Historia Clínica Electrónica
### Mastología & Cirugía General | On-Premise | Docker

---

## ¿Qué es HCE-MedPro?

Sistema integral de expediente clínico electrónico especializado para consultas de **Mastología** y **Cirugía General**, con integración PACS/DICOM completa, clasificación BI-RADS automatizada, estadificación TNM oncológica, y generación asistida de informes médicos.

Funciona 100% **On-Premise** (en sus propios servidores), sin dependencia de la nube.

---

## Inicio Rápido

```bash
# 1. Clonar el repositorio
git clone https://github.com/<org>/hce-medpro.git
cd hce-medpro

# 2. Configurar variables de entorno
cp .env.example .env
# Editar .env con sus valores (contraseñas, claves)

# 3. Generar claves de seguridad
python3 -c "import secrets; print('SECRET_KEY=' + secrets.token_hex(64))"
python3 -c "from cryptography.fernet import Fernet; print('ENCRYPTION_KEY=' + Fernet.generate_key().decode())"

# 4. Generar certificados SSL
bash scripts/gen-ssl.sh

# 5. Iniciar el sistema
docker compose up -d

# 6. Verificar que todo está corriendo
docker compose ps
```

**El sistema estará disponible en:**
| Servicio | URL |
|----------|-----|
| 🏥 Aplicación HCE | https://localhost |
| 📡 API REST | https://localhost/api/v1 |
| 🖼️ OHIF Viewer | https://localhost/viewer |
| 🔬 PACS Orthanc | http://localhost:8042 *(solo red interna)* |
| 📚 API Docs | https://localhost/api/v1/docs *(solo DEBUG=true)* |

---

## Arquitectura

```
┌─ Nginx (SSL/TLS) ────────────────────────────────┐
│  /          → Frontend React                      │
│  /api/v1    → Backend FastAPI                     │
│  /viewer    → OHIF Viewer                         │
│  /pacs      → Orthanc PACS                        │
└──────────────────────────────────────────────────┘
         │
    Red Docker
         │
┌─ Frontend ─┐  ┌─ Backend ──┐  ┌─ OHIF ──┐
│ React 18   │  │ FastAPI    │  │ Viewer  │
│ TypeScript │  │ Python 3.11│  │ DICOM   │
└────────────┘  └─────┬──────┘  └────┬────┘
                      │               │
              ┌───────▼───────────────▼──┐
              │   PostgreSQL 15           │
              │   Orthanc PACS            │
              └──────────────────────────┘
```

---

## Módulos Principales

### 🩺 Mastología
- Registro clínico completo con antecedentes gineco-obstétricos
- **Mastograma interactivo** SVG con 5 cuadrantes (CSO, CSI, CII, CIO, Retroareolar)
- Clasificación **BI-RADS** (0-6) con conducta automática y alertas
- Estadificación **TNM** (AJCC 8va ed.) con cálculo de estadio
- **Inmunohistoquímica** completa con subtipo molecular automático
- Seguimiento oncológico y control de citas

### ⚕️ Cirugía General
- Evaluación preoperatoria completa
- **Escala ASA** (I-VI) con guía clínica integrada
- **Índice de Charlson** con 19 comorbilidades + ajuste por edad
- Exploración abdominal por cuadrantes con signos clínicos
- Informe operatorio y seguimiento postoperatorio

### 🖼️ PACS / Imágenes DICOM
- Almacenamiento local vía **Orthanc** (compatible con mamógrafos y ecógrafos)
- Visualización diagnóstica con **OHIF Viewer 3.x**
- Vinculación de estudios DICOM con consultas del expediente
- Soporte de modalidades: MG, US, MR, CT, CR

### 📄 Informes Automáticos
- Borradores generados automáticamente desde los hallazgos
- Plantillas por tipo de consulta
- Revisión y firma digital del especialista

### 🔐 Seguridad
- Autenticación **JWT** con expiración de 8 horas (1 turno médico)
- 5 roles: Arquitecto Sistema, Médico Mastología, Médico Cirugía, Enfermería, Lectura
- **Audit log** completo de todas las acciones clínicas
- Cifrado AES-256 para datos sensibles
- Protección contra SQL Injection, XSS, CSRF

---

## Skills de Desarrollo (Claude.ai)

Para acelerar el desarrollo, instalar las skills incluidas en `skills/`:

| Skill | Activar cuando... |
|-------|------------------|
| `hce-clinical-mastologia` | Lógica clínica, BI-RADS, TNM, IHQ, escalas |
| `hce-frontend-premium` | Componentes React, mastograma, tokens CSS |
| `hce-backend-security` | FastAPI, JWT, PostgreSQL, seguridad |
| `hce-infraestructura-docker` | Docker, Nginx, Orthanc, SSL |
| `hce-dicom-pacs` | Integración DICOM, Orthanc API, OHIF |

---

## Estructura del Proyecto

```
hce-medpro/
├── docker-compose.yml          # Orquestación completa
├── .env.example                # Plantilla de variables de entorno
├── backend/                    # API FastAPI
│   ├── app/
│   │   ├── main.py
│   │   ├── config.py
│   │   ├── database.py
│   │   ├── models/             # SQLAlchemy ORM
│   │   ├── schemas/            # Pydantic validation
│   │   ├── routers/            # Endpoints REST
│   │   ├── services/           # Lógica clínica (BI-RADS, TNM, etc.)
│   │   ├── middleware/         # Seguridad, audit log
│   │   └── utils/              # JWT, cifrado
│   ├── migrations/             # Alembic
│   ├── tests/
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                   # React + TypeScript
│   ├── src/
│   │   ├── components/
│   │   │   ├── clinical/       # Mastograma, BI-RADS, TNM
│   │   │   ├── pacs/           # OHIF integration
│   │   │   └── ui/             # Componentes base
│   │   ├── pages/
│   │   ├── hooks/
│   │   ├── stores/             # Zustand
│   │   └── utils/
│   └── Dockerfile.prod
├── nginx/                      # Reverse proxy
│   ├── nginx.conf
│   └── conf.d/hce.conf
├── orthanc/                    # PACS config
│   └── orthanc.json
├── ohif/                       # DICOM viewer config
│   └── app-config.js
├── scripts/                    # Utilidades
│   ├── gen-ssl.sh
│   ├── backup.sh
│   └── start.sh
├── database/
│   └── init/                   # Scripts SQL iniciales
└── skills/                     # Skills para Claude.ai
    ├── hce-clinical-mastologia/
    ├── hce-frontend-premium/
    ├── hce-backend-security/
    ├── hce-infraestructura-docker/
    └── hce-dicom-pacs/
```

---

## Fases de Desarrollo

| Fase | Módulo | Semanas | Estado |
|------|--------|---------|--------|
| 1 | Infraestructura Docker + BD + Nginx | 1-2 | 🔵 Inicio |
| 2 | Backend: Auth, Pacientes, BI-RADS, TNM | 3-6 | ⬜ Pendiente |
| 3 | PACS: Orthanc + OHIF + Bridge | 7-8 | ⬜ Pendiente |
| 4 | Frontend: Dashboard, Formularios, Mastograma | 9-13 | ⬜ Pendiente |

---

## Requisitos del Servidor (On-Premise)

| Recurso | Mínimo | Recomendado |
|---------|--------|-------------|
| CPU | 4 núcleos | 8 núcleos |
| RAM | 8 GB | 16 GB |
| Disco SO | 50 GB SSD | 100 GB SSD |
| Disco PACS | 500 GB | 2 TB+ |
| Red | 100 Mbps | 1 Gbps |
| OS | Ubuntu 22.04 LTS | Ubuntu 24.04 LTS |

---

## Respaldo y Recuperación

```bash
# Respaldo manual inmediato
docker exec hce-backup sh /backup.sh

# Los respaldos automáticos se ejecutan a las 2 AM y 2 PM diariamente
# Ubicación: ./database/backups/

# Restaurar base de datos
gunzip -c database/backups/db_YYYYMMDD_HHMMSS.sql.gz | \
  docker exec -i hce-postgres psql -U hce_user -d hce_medpro
```

---

## Comandos Útiles

```bash
# Ver estado de todos los servicios
docker compose ps

# Ver logs en tiempo real
docker compose logs -f backend
docker compose logs -f orthanc

# Reiniciar un servicio específico
docker compose restart backend

# Ejecutar migraciones de BD
docker compose exec backend alembic upgrade head

# Crear usuario administrador inicial
docker compose exec backend python -m app.scripts.crear_admin

# Detener el sistema
docker compose down

# Actualizar el sistema (con datos preservados)
docker compose pull && docker compose up -d
```

---

## Contacto y Soporte

Sistema desarrollado por el Equipo HCE-MedPro.
Para soporte técnico o consultas clínicas, contactar al administrador del sistema.

---

*HCE-MedPro v1.0 · Mastología & Cirugía General · On-Premise · Docker*
