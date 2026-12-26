# ⚙️ Configuración MCP + Paso a Paso — HCE-MedPro
## Guía de Inicio para Desarrollo del Sistema

---

## PARTE 1: MCPs Necesarios para el Proyecto

### ¿Qué es un MCP?
Los MCPs (Model Context Protocol) son conectores que permiten a Claude.ai interactuar directamente con herramientas y servicios externos durante el desarrollo.

---

### MCPs ESENCIALES para este proyecto

#### 1. 📁 Google Drive MCP (Ya conectado)
**URL:** `https://drivemcp.googleapis.com/mcp/v1`
**Para qué se usa:**
- Almacenar y versionar la documentación del sistema
- Guardar los PDFs de informes médicos generados
- Compartir especificaciones con el equipo médico
- Archivar backups de configuración

**Acciones en este proyecto:**
```
- Guardar el Master Prompt y las Skills en Drive
- Almacenar diagramas de arquitectura
- Versionar el data model clínico
- Archivar plantillas de informes médicos
```

---

#### 2. 🐙 GitHub MCP
**Para conectar:** Buscar "GitHub" en Configuración → Conectores de Claude.ai
**Para qué se usa:**
- Repositorio de código fuente del sistema
- Control de versiones de migraciones de BD
- CI/CD para testing automático
- Code review del sistema clínico

**Repositorios a crear:**
```
hce-medpro/
├── hce-medpro-frontend     (React + TypeScript)
├── hce-medpro-backend      (FastAPI + Python)
├── hce-medpro-infrastructure (Docker + Nginx + PACS)
└── hce-medpro-docs         (Documentación clínica y técnica)
```

**Acciones MCP:**
- Crear issues por cada módulo (Mastograma, PACS, BI-RADS, etc.)
- Push de código generado por Claude directamente
- Pull requests para revisión de lógica clínica

---

#### 3. 🗄️ PostgreSQL MCP (Opcional — desarrollo avanzado)
**Para conectar:** Buscar "PostgreSQL" en el directorio de conectores
**Para qué se usa:**
- Claude puede consultar directamente la BD de desarrollo
- Validar esquemas de tablas clínicas
- Verificar queries de rendimiento
- Depurar datos de pacientes de prueba

**Nota de seguridad:** 
⚠️ SOLO conectar a BD de desarrollo/staging, NUNCA a producción con datos reales.

---

#### 4. 🐳 Docker MCP (Opcional — DevOps avanzado)
**Para conectar:** Buscar "Docker" en el directorio de conectores
**Para qué se usa:**
- Claude puede iniciar/detener servicios Docker
- Verificar logs de contenedores en tiempo real
- Diagnosticar problemas de red entre servicios
- Ejecutar migraciones de BD automáticamente

---

### MCPs Complementarios Recomendados

| MCP | Uso en HCE-MedPro | Prioridad |
|-----|-------------------|-----------|
| **Slack/Teams** | Notificaciones del sistema, alertas BI-RADS | Media |
| **Jira/Linear** | Gestión de tareas del desarrollo | Media |
| **SendGrid/Email** | Envío de informes a pacientes/médicos | Alta |
| **S3/MinIO** | Respaldo de imágenes DICOM en la nube | Alta |
| **Figma** | Diseño de pantallas clínicas | Baja |

---

## PARTE 2: Plugins Recomendados

### Para Claude.ai

| Herramienta | Función en el Proyecto | Cómo Activar |
|-------------|----------------------|--------------|
| **Web Search** | Consultar guías clínicas actualizadas (BI-RADS ACR, AJCC), buscar APIs DICOM, documentación FastAPI | Settings → Herramientas → Búsqueda Web |
| **Code Execution** | Ejecutar Python para validar lógica BI-RADS/TNM/Charlson | Settings → Herramientas → Ejecución de Código |
| **File Creation** | Generar archivos .py, .tsx, .yml, .sql directamente | Settings → Herramientas → Creación de Archivos |
| **Artifacts** | Crear previews de componentes React del mastograma | Automático en respuestas con código |
| **Deep Research** | Investigar protocolos médicos, normativas PACS, estándares DICOM | Settings → Herramientas → Investigación Profunda |

### Para VS Code (desarrollo local)
```
Extensiones recomendadas:
- Python (Microsoft) — Para FastAPI
- Pylance — Type checking Python
- Prettier — Formato de código React
- ESLint — Linting TypeScript
- Docker (Microsoft) — Gestión de contenedores
- PostgreSQL (Chris Kolkman) — Consultas BD
- REST Client — Testing de APIs
- Thunder Client — Alternativa a Postman
- GitLens — Historial de código
- SQLTools — Conexión a PostgreSQL
```

### Para Claude Code (si se usa CLI)
```bash
# Instalar Claude Code
npm install -g @anthropic-ai/claude-code

# Ejecutar en el directorio del proyecto
cd hce-medpro
claude

# Comandos útiles para este proyecto
/init          # Inicializar contexto del proyecto
/doctor        # Diagnosticar entorno de desarrollo
```

---

## PARTE 3: Paso a Paso — Inicio del Desarrollo

### 🔴 FASE 1: Preparación e Infraestructura
**Duración estimada: 1-2 semanas**

#### Semana 1 — Ambiente Local

**Día 1-2: Configuración del entorno**
```bash
# 1. Instalar Docker Desktop
# https://docs.docker.com/desktop/install/

# 2. Verificar instalación
docker --version         # Docker 24+
docker compose version   # v2.20+

# 3. Clonar repositorio base
git clone https://github.com/<org>/hce-medpro.git
cd hce-medpro

# 4. Crear estructura de proyecto
mkdir -p {frontend,backend,nginx,orthanc,ohif,scripts,database/{init,backups}}

# 5. Configurar variables de entorno
cp .env.example .env
# Editar .env con valores seguros
```

**Día 3-4: Primer levantamiento de servicios**
```bash
# Generar certificados SSL
bash scripts/gen-ssl.sh

# Iniciar solo PostgreSQL primero
docker compose up postgres -d

# Verificar conexión
docker exec -it hce-postgres psql -U hce_user -d hce_medpro

# Iniciar Orthanc
docker compose up orthanc -d

# Verificar Orthanc
curl http://localhost:8042/system
```

**Día 5: Backend FastAPI — Scaffolding**
```bash
# Crear proyecto FastAPI
cd backend
python -m venv venv
source venv/bin/activate  # Linux/Mac
# o: venv\Scripts\activate  # Windows

pip install fastapi uvicorn sqlalchemy alembic psycopg2-binary \
    pydantic python-jose passlib python-multipart

# Estructura inicial
fastapi-cli new app --template full

# Primer endpoint de salud
# app/main.py: GET /health → {"status": "ok", "version": "1.0.0"}

# Inicializar Alembic
alembic init migrations
```

**Día 5-7: Esquema de Base de Datos**
```bash
# Con Claude, generar:
# 1. Todos los modelos SQLAlchemy
# 2. Primera migración Alembic
# 3. Datos de prueba (fixtures)

# Ejecutar primera migración
alembic upgrade head

# Verificar tablas creadas
docker exec -it hce-postgres psql -U hce_user -d hce_medpro -c "\dt"
```

---

### 🟡 FASE 2: Backend Clínico
**Duración estimada: 3-4 semanas**

#### Sprint 1 (Semana 2-3): Core API

**Módulo 1: Pacientes**
```
Endpoints a implementar:
POST   /api/v1/pacientes           — Crear paciente
GET    /api/v1/pacientes           — Listar con paginación
GET    /api/v1/pacientes/{id}      — Obtener por ID
GET    /api/v1/pacientes/buscar    — Búsqueda por nombre/cédula
PUT    /api/v1/pacientes/{id}      — Actualizar
DELETE /api/v1/pacientes/{id}      — Desactivar (soft delete)

Reglas de negocio:
- Autoincremento número de expediente: EXP-YYYY-NNNN
- Validación de cédula única
- Cálculo automático de edad
- Búsqueda full-text con tsvector PostgreSQL
```

**Módulo 2: Autenticación**
```
Endpoints:
POST /api/v1/auth/login
POST /api/v1/auth/refresh
POST /api/v1/auth/logout
POST /api/v1/auth/cambiar-contrasena

Implementar:
- JWT con expiración 8 horas
- Refresh tokens rotativos
- Bloqueo de cuenta en 5 intentos fallidos
- Rate limiting: 10 intentos/minuto por IP
```

**Módulo 3: Usuarios y RBAC**
```
Endpoints (solo ARQUITECTO_SISTEMA):
POST   /api/v1/admin/usuarios
GET    /api/v1/admin/usuarios
PUT    /api/v1/admin/usuarios/{id}
PATCH  /api/v1/admin/usuarios/{id}/desactivar
GET    /api/v1/admin/audit-log

Roles a implementar:
- ARQUITECTO_SISTEMA
- MEDICO_MASTOLOGIA
- MEDICO_CIRUGIA
- ENFERMERIA
- LECTURA
```

#### Sprint 2 (Semana 3-4): Lógica Clínica

**Motor BI-RADS**
```python
# Tests obligatorios para este módulo:
def test_birads_4a_requiere_biopsia():
    resultado = validate_birads("4A", ...)
    assert resultado.requiere_biopsia == True

def test_birads_1_control_anual():
    resultado = validate_birads("1", ...)
    assert resultado.seguimiento_dias == 365

def test_birads_bilateral_toma_peor():
    resultado = validate_birads_bilateral("1", "5")
    assert resultado.categoria_prioritaria == "5"
```

**Motor TNM**
```python
# Tests TNM
def test_t1c_n0_m0_estadio_ia():
    tnm = TNMClassification("T1c", "N0", "M0")
    assert tnm.get_stage() == "Estadio IA"

def test_cualquier_m1_estadio_iv():
    tnm = TNMClassification("T1a", "N0", "M1")
    assert tnm.get_stage() == "Estadio IV"
```

**Índice de Charlson**
```python
# Tests Charlson
def test_charlson_sin_comorbilidades():
    score = calcular_charlson([], edad=45)
    assert score == 1  # +1 por década > 40

def test_charlson_diabetes_mas_irc():
    conditions = ["dm_sin_complicacion", "IRC_moderada"]
    score = calcular_charlson(conditions, edad=55)
    assert score == 1 + 2 + 1  # DM(1) + IRC(2) + edad(1)
```

---

### 🟢 FASE 3: PACS Integration
**Duración estimada: 2 semanas**

```bash
# Semana 5: Configurar Orthanc completamente
# 1. Configurar acceso a equipos médicos (worklist DICOM)
# 2. Configurar OHIF para conectar con Orthanc
# 3. Implementar OrthancService en FastAPI

# Semana 6: API Bridge
# 1. Endpoint para listar estudios de un paciente
# 2. Endpoint para asociar estudio a consulta
# 3. Endpoint para obtener thumbnails
# 4. Iframe OHIF en frontend

# Tests de integración:
# - Subir estudio DICOM de prueba
# - Verificar aparece en OHIF
# - Asociar estudio a consulta de mastología
# - Ver estudio desde la consulta
```

---

### 🔵 FASE 4: Frontend React
**Duración estimada: 4-5 semanas**

#### Sprint 1 (Semana 7-8): Foundation
```bash
# Crear proyecto React
npx create-react-app frontend --template typescript
cd frontend

# Instalar dependencias
npm install \
  react-router-dom \
  zustand \               # State management
  react-query \           # Data fetching
  react-hook-form \       # Formularios
  zod \                   # Validación
  date-fns \              # Fechas en español
  @heroicons/react \      # Iconos médicos
  recharts \              # Gráficos (seguimiento oncológico)
  lucide-react            # Iconos adicionales

# Configurar sistema de diseño HCE
# - Variables CSS (tokens de diseño)
# - Layout base (Sidebar + Header paciente)
# - Componentes UI base (Button, Input, Badge, Modal)
```

#### Sprint 2 (Semana 9): Módulo Pacientes
```
Pantallas a implementar:
1. Lista de pacientes con búsqueda en tiempo real
2. Formulario alta de paciente
3. Expediente del paciente (timeline de consultas)
4. Header paciente persistente
```

#### Sprint 3 (Semana 10-11): Formularios Clínicos
```
Prioridad 1 - Mastología:
1. Formulario de consulta mastológica completo
2. Mastograma interactivo SVG
3. Selector BI-RADS con colores
4. Formulario TNM
5. Formulario IHQ
6. Preview del informe

Prioridad 2 - Cirugía:
1. Formulario consulta quirúrgica
2. Selector ASA con descripción clínica
3. Calculadora Charlson interactiva
4. Examen abdominal por cuadrantes
5. Formulario operatorio
```

#### Sprint 4 (Semana 12): PACS + Admin
```
1. Galería de estudios DICOM del paciente
2. Integración OHIF Viewer (iframe)
3. Asociación estudio ↔ consulta
4. Panel administrador (gestión de usuarios)
5. Audit log viewer
6. Dashboard con métricas
```

---

## PARTE 4: Comandos Útiles para Desarrollo con Claude

### Cómo pedirle a Claude que implemente cada módulo:

```
# Ejemplo de prompt para implementar un módulo:

"Usando el MASTER_PROMPT del HCE-MedPro y la skill hce-backend-security,
implementa el endpoint completo para crear una consulta de mastología.

Incluye:
- Modelo SQLAlchemy completo
- Schema Pydantic de entrada y salida  
- Router FastAPI con validaciones
- Servicio con lógica BI-RADS
- Tests unitarios
- Migración Alembic

El código debe ser producción-ready con manejo de errores en español."
```

```
# Para el mastograma:

"Usando el MASTER_PROMPT y la skill hce-frontend-premium,
implementa el componente React MamaView del mastograma interactivo.

Requisitos:
- SVG anatómico realista de una mama con los 5 cuadrantes
- Al hacer click en cuadrante, abrir modal de registro de hallazgos
- Los hallazgos se muestran como overlays con colores según urgencia
- Compatible con los tipos TypeScript definidos en las skills
- Accesible (WCAG 2.1 AA)
- Exportable como PNG"
```

---

## PARTE 5: Checklist de Lanzamiento

### Antes de ir a producción:
- [ ] Cambiar todas las contraseñas del .env.example
- [ ] Verificar que DEBUG=false en producción
- [ ] Confirmar que PostgreSQL no está expuesto externamente
- [ ] Probar respaldo y restauración de BD
- [ ] Probar respaldo y restauración de PACS
- [ ] Verificar audit log registra todas las acciones clínicas
- [ ] Capacitar usuarios en el sistema
- [ ] Documentar procedimiento de recuperación ante desastres
- [ ] Verificar que los certificados SSL están correctamente instalados
- [ ] Probar desde una tablet médica (viewport 768px)
- [ ] Revisar logs de Nginx por errores
- [ ] Verificar conectividad DICOM con equipos médicos reales

---

*Guía v1.0 — HCE-MedPro — Generada por el Equipo Médico-Tecnológico*
