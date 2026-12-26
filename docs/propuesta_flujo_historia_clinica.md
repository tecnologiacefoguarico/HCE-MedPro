# Propuesta de Nuevo Flujo de Historia Clínica

## Estructura y Orden del Flujo

El flujo de creación de historia clínica se simplifica y reestructura en el siguiente orden secuencial para mejorar la experiencia de usuario y la velocidad de registro:

**Paciente -> Consulta -> Especialidad**

### Jerarquía de Datos

- **1 Paciente**: Entidad base.
- **1 Expediente**: Identificador único por paciente, con nuevo formato que incluye prefijo de la institución (ej: `INST-EXP-2026-0001`).
- **N Consultas**: Múltiples eventos de consulta asociados a un paciente/expediente. Cada consulta incluye su propia "Fecha de Evaluación".
- **N Especialidades**: Formularios y detalles clínicos asociados a la consulta (**Mastología**, **Cirugía General**, **Ginecología y Obstetricia**), cada uno como tabla de especialización mediante JOIN 1:1 con `consultas.id` (patrón "Ley del Expediente Único").

### Especialidades Soportadas (Fase 4)

| Especialidad | Tabla de especialización | Rol RBAC | Router | Página frontend |
|---|---|---|---|---|
| Mastología | `consultas_mastologia` | `MEDICO_MASTOLOGIA` | `consultas_mastologia.py` | `ConsultaMastologiaPage.tsx` |
| Cirugía General | `consultas_cirugia_general` | `MEDICO_CIRUGIA` | `consultas_cirugia.py` | `ConsultaCirugiaPage.tsx` |
| **Ginecología y Obstetricia** | **`consultas_ginecologia_obstetricia`** | **`MEDICO_GINECO_OBSTETRICIA`** | **`consultas_ginecologia.py`** | **`ConsultaGinecologiaPage.tsx`** |

### Subsistemas Transversales

**1. Dictado Voz a Texto (Voice-to-Text)**: aplicable a **todas las especialidades** (Mastología, Cirugía General, Ginecología y Obstetricia). Es un subsistema de asistencia clínica que se integra como componente reutilizable dentro de cada formulario de consulta, permitiendo al especialista narrar la interacción con la paciente durante el encuentro y poblar automáticamente los campos correspondientes de la historia clínica. Ver sección **9. Subsistema de Dictado Voz a Texto (Transversal a Todas las Especialidades)**.

**2. Adjuntos de Imagenología e Imágenes en Consulta**: cualquier consulta de cualquiera de las especialidades permite al profesional **adjuntar imágenes o archivos de imagenología** (ecografías, fotos de lesiones, capturas colposcópicas, fotografías de heridas quirúrgicas, radiografías no DICOM, resultados escaneados, etc.) directamente al registro de la consulta. Estos adjuntos son complementarios a la integración PACS/Orthanc (que persiste para estudios DICOM propiamente dichos). Ver sección **10. Subsistema de Adjuntos de Imagenología e Imágenes en Consulta (Transversal a Todas las Especialidades)**.

---

## 1. Paso 1: Creación del Paciente (Formulario Básico)

Se reducirá significativamente la fricción de entrada, solicitando solo lo esencial.

**8 Campos Requeridos Iniciales:**

1. **Nombres** (mientras escribe sea solo Mayúscula)
2. **Apellidos** (mientras escribe sea solo Mayúscula)
3. **Cédula** (Formateada por ejemplo: V-14.063.005)
4. **Edad** (Se mostrarán ambos en el formulario: `fecha_nacimiento` y la `edad` calculada dinámicamente).
5. **Sexo** ("M", "F", "Otro")
6. **estado civil** (Solter@, Casad@)
7. **Ocupación**
8. **Fecha de Evaluación** (Automática para la consulta. Locale: `es-VE`,Huso horario: UTC-04:00 todo el año, timezone: `America/Caracas` Fecha corta Ej: 10 de julio de 2026).
9. **Número de Expediente** (Generado automáticamente con prefijo institucional).

_Nota: Los demás campos (teléfono Eje: 0424-347.5271, correo "Validando que sea un email", EPS, régimen, etc.) seguirán existiendo en el sistema pero pasarán a ser completamente **opcionales** en este primer paso._

---

## 2. Paso 2: Persistencia y Transición en Memoria (Estado + BD)

Una vez completados los datos básicos:

1. El registro se guarda y persiste inmediatamente en la **Base de Datos**.
2. Simultáneamente, el paciente recién creado se mantiene en la **memoria del frontend** (Zustand store).
3. Esto permite que el usuario pase al siguiente paso **sin recargar la página**, manteniendo una percepción de velocidad (Speed-to-market y UX excelente).

---

## 3. Paso 3: Selección de Consulta y Especialidad

Con el paciente y su expediente listos en estado:

- El médico selecciona el tipo de consulta.
- Se redirige inmediatamente a la especialidad correspondiente (**Mastología**, **Cirugía**, **Ginecología y Obstetricia**), aprovechando el contexto ya cargado.

---

## 4. Especialidad: Ginecología y Obstetricia (NUEVO)

Se crea e integra en el flujo de consulta el módulo de **Ginecología y Obstetricia**, tomando como referencia el formato de Historia Clínica definido en `docs/HCGinecologia y Obstetricia.md` (7 secciones). El modelo de datos sigue el patrón **campos estructurados + JSONB** ya establecido en `ConsultaMastologia` y `ConsultaCirugiaGeneral`:

- **Campos estructurados relacionales** para datos clave con validación a nivel BD (fórmula obstétrica, citología, vitales, score O-RADS/FIGO, fecha de última menstruación, edad gestacional).
- **Columnas `JSONB`** para secciones flexibles que pueden evolucionar sin migrar (examen pélvico, imagenología, plan terapéutico multinivel, IA/notes).

### 4.1. Mapeo del Formato de Historia Clínica al Modelo de Datos

| Sección del formato `HCGinecologia y Obstetricia.md` | Modelo de datos |
|---|---|
| **1. Identificación y cronología clínica** | Hereda de `Consulta` + `Paciente` (ya existentes): `fecha_consulta`, `motivo_consulta`. Nuevo campo `enfermedad_actual` Text. |
| **2.1 Antecedentes personales y quirúrgicos** | `antecedentes_personales` JSONB (patologías crónicas, alergias, procedimientos previos), `preferencia_abordaje_quirurgico` Enum(`v-NOTES`,`Laparoscopia`,`Robótica`,`Minilaparotomía`), `hl7_fhir_compatible` Boolean. |
| **2.2 Antecedentes gineco-obstétricos** | **Estructurado:** `gesta`, `para`, `abortos`, `cesareas`, `hijos_vivos` Int, `menarquia` Int, `ciclos_menstruales` String, `fum` Date (fecha última menstruación), `metodo_anticonceptivo` Enum(`Implante`,`DIU`,`Otro`), `anticonceptivo_detalle` Text, `vacunacion_vph` Boolean, `dosis_vph` Int, `citologia_vph_fecha` Date, `citologia_vph_hallazgo` Text. |
| **2.3 Sexología clínica (SEGO 2026)** | `salud_sexual` JSONB ({ `libido`, `dispareunia`, `orgasmia`, `anamnesis` }). |
| **3.1 Signos vitales y nutrición** | **Estructurado:** `pa_sistolica`, `pa_diastolica`, `frecuencia_cardiaca`, `peso_kg`, `talla_cm`, `estado_general` String. `imc` calculado como propiedad. |
| **3.2 Examen mamario y axilar** | `examen_mamario` JSONB ({ `hallazgos`: [], `nodulos`: [], `secreciones`, `alteraciones_cutaneas` }). |
| **3.3 Examen pélvico avanzado** | `examen_pelvico` JSONB ({ `genitales_externos`, `especuloscopia`: { `cervix`, `leucorrea` }, `tacto_bimanual`: { `tamano_uterino`, `anexos`, `dolor_movilizacion`, `nodos_fondo_saco` } }). |
| **4.1 Ecografía y Doppler (SOCHOG/ACR)** | `ecografia` JSONB ({ `morfologia_uterina`, `endometrio`, `anexos`, `obstetricia`: { `rcf`, `detalle` } }). |
| **4.2 RM y estadificación FIGO** | **Estructurado:** `orads_mr_score` Enum(`1`,`2`,`3`,`4`,`5`), `figo_invasion_miometrial` Enum(`<50`,`>50`), `figo_invasion_estromal_cervical` Boolean, `compatible_dicom` Boolean. |
| **4.3 Mapeo de endometriosis y adenomiosis** | `endometriosis` JSONB ({ `focos`: [`Tabique Rectovaginal`, `Ligamentos Uterosacros`, `Vejiga`, `Recto`], `adenomiosis_dx_diferencial` Text }). |
| **5. Asistencia por IA generativa (prompt)** | `notas_dictado` Text, `transcripcion_ia` JSONB — datos poblados por el subsistema de voz a texto (ver sección 9). |
| **6.1 Impresión diagnóstica** | `diagnosticos` JSONB (array `{codigo, descripcion}` CIE-10). |
| **6.2 Plan terapéutico multinivel** | `plan_manejo` Text, `medicamentos` JSONB, `estudios_solicitados` JSONB, `proxima_cita_dias` Int. |
| **6.3 Salud preventiva y guías** | `prevencion` JSONB ({ `oasis`, `habitos_vida`, `cribado_vph` }). |
| **7. Firma y validación médica** | Hereda de `Consulta`: `informe_generado`, `informe_firmado`. Próxima evaluación programada vía `proxima_cita_dias`. |

### 4.2. Modelo SQLAlchemy: `ConsultaGinecologiaObstetricia`

**Archivo:** `backend/app/models/models.py` (nueva clase)

Patrón idéntico a `ConsultaMastologia` y `ConsultaCirugiaGeneral`: FK CASCADE unique a `consultas.id`, hereda `TimestampMixin`, usa `UUID` PK.

```python
class ConsultaGinecologiaObstetricia(Base, TimestampMixin):
    """Datos específicos de Ginecología y Obstetricia."""
    __tablename__ = "consultas_ginecologia_obstetricia"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), unique=True, nullable=False
    )

    enfermedad_actual: Mapped[str | None] = mapped_column(Text)

    # ── 2.1 Antecedentes personales y quirúrgicos ────────
    antecedentes_personales: Mapped[dict | None] = mapped_column(JSONB)
    preferencia_abordaje_quirurgico: Mapped[str | None] = mapped_column(
        SAEnum("v-NOTES", "Laparoscopia", "Cirugía Robótica", "Minilaparotomía",
               name="abordaje_quirurgico_gineco_enum")
    )
    hl7_fhir_compatible: Mapped[bool | None] = mapped_column(default=True)

    # ── 2.2 Gineco-obstétricos (Fórmula Obstétrica Pro) ────
    gesta: Mapped[int | None] = mapped_column(default=0)
    para: Mapped[int | None] = mapped_column(default=0)
    abortos: Mapped[int | None] = mapped_column(default=0)
    cesareas: Mapped[int | None] = mapped_column(default=0)
    hijos_vivos: Mapped[int | None] = mapped_column(default=0)
    menarquia: Mapped[int | None]
    ciclos_menstruales: Mapped[str | None] = mapped_column(String(200))
    fum: Mapped[date | None] = mapped_column(Date, comment="Fecha última menstruación")
    metodo_anticonceptivo: Mapped[str | None] = mapped_column(
        SAEnum("Implante subdérmico", "DIU", "Otro", name="anticonceptivo_enum")
    )
    anticonceptivo_detalle: Mapped[str | None] = mapped_column(Text)
    vacunacion_vph: Mapped[bool | None]
    dosis_vph: Mapped[int | None]
    citologia_vph_fecha: Mapped[date | None]
    citologia_vph_hallazgo: Mapped[str | None] = mapped_column(Text)

    # ── 2.3 Sexología clínica (SEGO 2026) ─────────────────
    salud_sexual: Mapped[dict | None] = mapped_column(JSONB)

    # ── 3.1 Signos vitales y nutrición ────────────────────
    pa_sistolica: Mapped[int | None]
    pa_diastolica: Mapped[int | None]
    frecuencia_cardiaca: Mapped[int | None]
    peso_kg: Mapped[float | None]
    talla_cm: Mapped[float | None]
    estado_general: Mapped[str | None] = mapped_column(String(200))

    # ── 3.2/3.3 Examen físico ────────────────────────────
    examen_mamario: Mapped[dict | None] = mapped_column(JSONB)
    examen_pelvico: Mapped[dict | None] = mapped_column(JSONB)

    # ── 4.1 Ecografía y Doppler ───────────────────────────
    ecografia: Mapped[dict | None] = mapped_column(JSONB)

    # ── 4.2 RM y estadificación FIGO ──────────────────────
    orads_mr_score: Mapped[str | None] = mapped_column(
        SAEnum("1", "2", "3", "4", "5", name="orads_mr_enum")
    )
    figo_invasion_miometrial: Mapped[str | None] = mapped_column(
        SAEnum("<50", ">50", name="figo_miometrial_enum")
    )
    figo_invasion_estromal_cervical: Mapped[bool | None]
    compatible_dicom: Mapped[bool | None] = mapped_column(default=True)

    # ── 4.3 Mapeo endometriosis y adenomiosis ─────────────
    endometriosis: Mapped[dict | None] = mapped_column(JSONB)

    # ── 5. Asistencia IA / notas no estructuradas ─────────
    notas_dictado: Mapped[str | None] = mapped_column(Text)
    transcripcion_ia: Mapped[dict | None] = mapped_column(JSONB, comment="Datos extraídos del dictado por voz a texto")

    # ── 6.1 Diagnóstico / 6.2 Plan / 6.3 Prevención ───────
    diagnosticos: Mapped[list[dict] | None] = mapped_column(JSONB)
    plan_manejo: Mapped[str | None] = mapped_column(Text)
    medicamentos: Mapped[list[dict] | None] = mapped_column(JSONB)
    estudios_solicitados: Mapped[list[dict] | None] = mapped_column(JSONB)
    prevencion: Mapped[dict | None] = mapped_column(JSONB)
    proxima_cita_dias: Mapped[int | None]

    # └─ Relación ──────────────────────────────────────────
    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="ginecologia")
```

**Nueva relación en `Consulta`** (`models.py`, dentro de la clase `Consulta`):

```python
ginecologia: Mapped[ConsultaGinecologiaObstetricia | None] = relationship(
    "ConsultaGinecologiaObstetricia", back_populates="consulta",
    uselist=False, cascade="all, delete-orphan"
)
```

**Registro en `models/__init__.py`**: añadir `ConsultaGinecologiaObstetricia` a imports y `__all__`.

### 4.3. Propiedad Calculada: IMC

```python
@property
def imc(self) -> float | None:
    if self.peso_kg and self.talla_cm and self.talla_cm > 0:
        return round(self.peso_kg / (self.talla_cm / 100) ** 2, 1)
    return None
```

### 4.4. Extensión de Enums PostgreSQL (Migración `002`)

Los enums en PostgreSQL son inmutables; la migración `002_ginecologia_obstetricia.py` debe usar `ALTER TYPE ... ADD VALUE` para los existentes y `CREATE TYPE` para los nuevos:

| Enum | Acción | Valores nuevos |
|---|---|---|
| `especialidad_enum` | ALTER ADD VALUE | `"Ginecología y Obstetricia"` |
| `rol_usuario_enum` | ALTER ADD VALUE | `MEDICO_GINECO_OBSTETRICIA` |
| `recurso_audit_enum` | ALTER ADD VALUE | `ginecologia_obstetricia` |
| `abordaje_quirurgico_gineco_enum` | CREATE TYPE | `v-NOTES`, `Laparoscopia`, `Cirugía Robótica`, `Minilaparotomía` |
| `anticonceptivo_enum` | CREATE TYPE | `Implante subdérmico`, `DIU`, `Otro` |
| `orads_mr_enum` | CREATE TYPE | `1`..`5` |
| `figo_miometrial_enum` | CREATE TYPE | `<50`, `>50` |

### 4.5. RBAC y Auditoría

- **Nuevo rol**: `MEDICO_GINECO_OBSTETRICIA` en `ROLES_VALIDOS` (`models/usuario.py`), propagado a `schemas/auth.py` (`UsuarioCreate.rol`, `UsuarioUpdate.rol`, `UsuarioTokenInfo.rol` — Literales).
- **Constante de router**: `ROLES_GINECO = ("MEDICO_GINECO_OBSTETRICIA", "ARQUITECTO_SISTEMA")`.
- **Audit log**: nuevo recurso `ginecologia_obstetricia` en `RECURSOS_ENUM` (`models/audit_log.py`). Reutilizar acciones existentes `CONSULTA_CREADA`, `CONSULTA_ACTUALIZADA`, `CONSULTA_FIRMADA`, `INFORME_FIRMADO`. Para el subsistema de voz, añadir acción `DICTADO_TRANSCRITO` (ver 9.6).

### 4.6. Schema Pydantic (`backend/app/schemas/consulta.py`)

Adicional a `ConsultaMastologiaCreate/Update/Response`:

- `ConsultaGinecologiaCreate` (con `especialidad` pattern `"^Ginecología y Obstetricia$"`).
- `ConsultaGinecologiaUpdate` (PATCH semántico, todos los campos opcionales).
- `ConsultaGinecologiaResponse` (incluye IMC calculado, datos de paciente y médico).
- Reutilizar `DiagnosticoCIE10`, `MedicamentoOrden`, `EstudioSolicitado`, `FirmarInformeRequest`, `InformeFirmadoResponse`.

Validaciones clínicas a aplicar (siguiendo el modelo de `clinical_services.py`):
- `menarquia` 8–20, `gesta/para/abortos/cesareas/hijos_vivos` 0–25.
- `dosis_vph` 0–3.
- `pa_sistolica` 60–250, `pa_diastolica` 30–150, `frecuencia_cardiaca` 30–220.

### 4.7. Router: `backend/app/routers/consultas_ginecologia.py`

Patrón idéntico a `consultas_mastologia.py` con 5 endpoints:

| Método | Ruta | Roles | Descripción |
|---|---|---|---|
| POST | `/consultas/ginecologia/` | `MEDICO_GINECO_OBSTETRICIA`, `ARQUITECTO_SISTEMA` | Crea atómico `consultas` + `consultas_ginecologia_obstetricia`. |
| GET | `/consultas/ginecologia/{id}` | autenticado | JOIN 3 capas (base + gineco). |
| PUT | `/consultas/ginecologia/{id}` | `ROLES_GINECO` | PATCH semántico, bloqueo si `informe_firmado`. |
| POST | `/consultas/ginecologia/{id}/firmar` | `ROLES_GINECO` | Firma irreversible. |
| GET | `/consultas/ginecologia/paciente/{id_paciente}` | autenticado | Historial gineco del paciente. |

**Registro en `main.py`** (líneas 17 imports + 166 include_router):

```python
from app.routers import (
    auth, pacientes, consultas_mastologia, consultas_cirugia,
    consultas_ginecologia, pacs, reportes, admin,
)
...
app.include_router(consultas_ginecologia.router, prefix=PREFIX)
```

### 4.8. Reportes PDF (`backend/app/routers/reportes.py`)

Nuevo endpoint `GET /reportes/ginecologia/{id_consulta}` que genera PDF informe Ginecología siguiendo el template HTML/CSS de `reportes.py` (mismo `CSS_INFORME`). Renderiza las 7 secciones del formato.

**Corrección obligatoria en frontend `obtenerReporteUrl`**: sustituir el operador ternario binario actual (`especialidad === 'Mastología' ? 'mastologia' : 'cirugia'`) por un `Record<Especialidad, string>` mapeando las 3 especialidades.

### 4.9. Motor de Servicios Clínicos (`backend/app/services/clinical_services.py`)

Añadir (siguiendo el patrón de `evaluar_birads` y `calcular_charlson` con tests embebidos):

- `calcular_edad_gestacional(fum, fecha_consulta)`: عمر gestacional en semanas + días (regla Naegele).
- `evaluar_orads(score: int)`: retorna descripción y conducta siguiendo criterios SOCHOG/ACR.
- `calcular_imc(peso_kg, talla_cm)`: clasificación nutricional OMS (bajo peso / normal / sobrepeso / obesidad I-II-III).
- `evaluar_figo(estadio)`: mapeo de estadio FIGO a conducta.

### 4.10. Frontend

**Tipos** (`frontend/src/types.ts`):
- Ampliar `Rol` con `'MEDICO_GINECO_OBSTETRICIA'`.
- Ampliar `Especialidad` con `'Ginecología y Obstetricia'`.
- Nueva interface `ConsultaGinecologia` (campos estructurados + `examen_pelvico`, `ecografia`, `endometriosis`, `transcripcion_ia`, `prevencion` como objetos).
- `TipoConsulta` ampliada con `'Control Prenatal'`, `'Control Postparto'`, `'Citología'`.

**API** (`frontend/src/services/api.ts`):
- `crearConsultaGinecologia`, `obtenerConsultaGinecologia`, `listarConsultasGinecologia`, `firmarConsultaGinecologia`.
- Corrección `obtenerReporteUrl` → `Record<Especialidad,string>`.

**Router** (`frontend/src/App.tsx`):
- `/pacientes/:idPaciente/ginecologia` → `<ConsultaGinecologiaPage />`
- Ampliar `ConsultaDetallePage` param `:especialidad` a `'mastologia' | 'cirugia' | 'ginecologia'`.

**Páginas** (`frontend/src/pages/`):
- `ConsultaGinecologiaPage.tsx` (nueva, ~800 líneas, patrón de `ConsultaMastologiaPage`).
- `PacienteDetallePage.tsx` (modificar): añadir `listarConsultasGinecologia` al `Promise.all`, filtro `'ginecologia'`, botón `+ Ginecología`, rama `consulta_ginecologia` en timeline (badge O-RADS/EG/citología).
- `ConsultaDetallePage.tsx` (modificar): cambiar el bisect `esMastologia ? ... : ...` por `switch(especialidad)` e incluir rama Ginecología con sus campos.
- `DashboardPage.tsx` (modificar): añadir tarjeta "Ginecología y Obstetricia" → `/ginecologia`.
- `Header.tsx` (modificar): `getRolLabel` con `MEDICO_GINECO_OBSTETRICIA`.

**Componente clínico** (`frontend/src/components/clinical/PelvisDiagrama.tsx`, nuevo):
SVG interactivo siguiendo el patrón del `Mastograma.tsx` — genitales externos, cérvix/anexos clicables para mapear hallazgos del examen pélvico al `examen_pelvico` JSONB.

### 4.11. Identidad de la Especialidad en el Flujo

- En el **Dashboard**, tarjeta con icono `Stethoscope` (Lucide) y etiqueta "Ginecología y Obstetricia".
- En la **selección de consulta** luego de crear paciente, tercera opción junto a Mastología y Cirugía.
- En **PacienteDetallePage**, botón "+ Ginecología" en color accent (distinto de primary de Mastología y success de Cirugía, definido en `index.css`).
- El filtro de timeline "Ginecología" muestra solo consultas de esta especialidad.

---

## 5. Mastología y Cirugía General (sin cambios estructurales en el formulario)

Las especialidades existentes se mantienen. Las modificaciones que reciben son:
1. Integración del **botón de dictado voz a texto** en sus formularios (ver sección 9).
2. Integración de la **sección de adjuntos de imagenología/imágenes** en sus formularios y vistas de detalle (ver sección 10) — el modelo `AdjuntoConsulta` es transversal, ya asociado a `consultas.id`, por lo que las dos especialidades existentes lo consumen sin tocar su tabla de especialización.
3. Corrección de `obtenerReporteUrl` para que no caiga erróneamente en `cirugia` cuando la especialidad sea Ginecología.
4. Refactor opcional: extraer el componente `Seccion` colapsable (duplicado en `ConsultaMastologiaPage` y `ConsultaCirugiaPage`) a `frontend/src/components/ui/Section.tsx` y reutilizarlo en las tres especialidades.

---

## 6. Listado de Nº de Expediente Format

Continúa el formato actual `EXP-YYYY-NNNN` generado por `pacientes.py` (`_generar_nro_expediente`). La propuesta del prefijo institucional `INST-EXP-2026-0001` se implementará al incorporar `config.py` con `INSTITUCION_PREFIJO`.

---

## 7. Validación de Campos Opcionales tras Paciente

Se mantiene que los campos opcionales (teléfono, correo, EPS, régimen) pueden completarse posteriormente desde `PacienteDetallePage`.

---

## 8. Filtro de Validaciones Clínicas

Las reglas del `AGENTS.md` se extienden a Ginecología y Obstetricia:

**O-RADS MR**:
- Score 1–5 con conducta automática (observación vs. intervención).
- Score 4–5 → requiere confirmación explícita y derivación a consejo genético si hay sospecha de cáncer hereditario.

**FIGO**:
- Invasión miometrial `<50%` vs `>50%`: define estadio IA vs IB (endometrio).
- Invasión estromal cervical positiva cambia estadio a II.

**Salud Sexual (SEGO 2026)**:
- Exploración opcional según paciente, documentación respetuosa y libre de tabúes.
- No es bloqueante; el profesional decide su completitud según el contexto clínico.

**Consentimiento informado** (compartido con Cirugía):
- Procedimientos `v-NOTES`, `Cirugía Robótica`, `Histerectomía` requieren consentimiento firmado previo (validación idéntica a `consultas_cirugia.py` líneas 405–417).

---

## 9. Subsistema de Dictado Voz a Texto (Transversal a Todas las Especialidades)

### 9.1. Objetivo

**Resumen de Voz a Texto en Tiempo Real** en el procesamiento automatizado de la interacción verbal entre el especialista y la paciente durante la consulta. Aplica a **Mastología**, **Cirugía General** y **Ginecología y Obstetricia** indistintamente. El flujo completo del subsistema es:

1. **Captura y Procesamiento:** el sistema utiliza módulos de IA que escuchan y transcriben la conversación de forma simultánea al encuentro clínico, estructurándola según los campos que componen la historia clínica según la especialidad activa. Este caso de uso está diseñado para que el profesional gane tiempo y calidad en la atención.
2. **Extracción Automática de Datos:** la tecnología identifica y extrae puntos clave de la anamnesis según especialidad — por ejemplo, en Ginecología y Obstetricia el motivo de la consulta y la descripción de los síntomas actuales — generando un **archivo de conversación** asociado a la consulta.
3. **Estructuración del Registro:** en lugar de una transcripción literal y desordenada, la IA organiza la información para que el registro clínico siga una estructura coherente y eficiente, según los campos de la especialidad. Esto permite optimizar el procesamiento de información médica y que el médico se centre en el diagnóstico en lugar de en la escritura manual.
4. **Integración en la Historia Clínica:** los datos procesados se incorporan directamente en los campos correspondientes de la ficha de la paciente, asegurando que se cumplan los protocolos de registro con mayor exactitud.

### 9.2. Arquitectura Híbrida

Se adopta un enfoque **híbrido** con dos modos seleccionables por el usuario:

| Modo | Tecnología | Pros | Contras |
|---|---|---|---|
| **A. Rápido (client-side)** | Web Speech API nativa del navegador (`SpeechRecognition` / `webkitSpeechRecognition`) | Sin dependencias, sin carga al servidor, latencia baja, streaming en vivo. | Chrome/Edge sobre HTTPS o `localhost`; precisión estándar; depende del motor del navegador. |
| **B. Preciso (server-side)** | Whisper on-premise contenerizado (Docker) con `faster-whisper`/`whisper.cpp`, modelo `medium` o `large-v2` en español | Mayor precisión en español médico, funciona 100% offline (on-premise, cumple privacidad), soporta transcripciones de sesiones largas. | Requiere nuevo contenedor, uso de GPU recomendada, latencia por chunk. |

**Conmutador en UI**: `<VoiceModeToggle>` que alterna entre "Rápido (navegador)" y "Preciso (Whisper)". Persistencia de preferencia en `localStorage` (`hce_voice_mode`).

### 9.3. Modo A — Web Speech API (client-side)

**Wrapper tipado:** `frontend/src/utils/speech.ts`

```ts
type VoiceLang = 'es-ES' | 'es-VE' | 'es-MX' | 'es-CO';

interface SpeechConfig {
  lang: VoiceLang;
  continuous: boolean;
  interimResults: boolean;
  maxAlternatives: number;
}

interface SpeechRecognitionResultLike {
  transcript: string;
  confidence: number;
  final: boolean;
}

class WhisperLikeRecognition {
  start(): void;
  stop(): void;
  abort(): void;
  onresult: (e: { results: SpeechRecognitionResultLike[] }) => void;
  onerror: (e: { error: string; message: string }) => void;
  onend: () => void;
}
```

**Soporte del navegador**: `const SpeechRecognition = window.SpeechRecognition || window.webkitSpeechRecognition;`
**Fallback**: si `SpeechRecognition` es `undefined`, el botón de dictado se deshabilita y se muestra tooltip "Tu navegador no soporta dictado; usa modo Whisper".

**Tipos TypeScript**: TS 6 no incluye `SpeechRecognition` por defecto. Declaración de tipos en `frontend/src/types/voice.d.ts` (o instalar `@types/dom-speech-recognition` como devDependency).

### 9.4. Modo B — Whisper on-premise (server-side)

#### Contenedor Docker (`docker-compose.yml`)

```yaml
whisper:
  image: fedirz/faster-whisper:latest   # alternativamente onerahmet/openai-whisper-asr-webservice
  container_name: hce_whisper
  restart: unless-stopped
  networks:
    - hce_back                            # interno: backend habla con él
  volumes:
    - ./whisper/models:/root/.cache/whisper
  environment:
    - WHISPER_MODEL=medium                # large-v2 con GPU para máxima precisión
    - WHISPER_LANGUAGE=es
  ports:
    - "127.0.0.1:8001:8000"               # nunca exponer externamente
  # deploy: (si GPU disponible)
  #   resources:
  #     reservations:
  #       devices:
  #         - driver: nvidia
  #           count: 1
  #           capabilities: [gpu]
```

#### Backend — `backend/app/services/voice_service.py`

Servicio async que:
1. Recibe `audio/webm` (Opus) o `audio/wav` en `multipart/form-data` desde el frontend.
2. Reenvía el payload al endpoint `http://whisper:8000/asr` usando `httpx.AsyncClient`.
3. Recibe `{ text: string, segments: [...], language: string }`.
4. Opcionalmente ejecuta `extraccion_datos_clinicos(texto, especialidad)` para mapear la transcripción a campos de la ficha (ver 9.5).
5. Registra `AuditLog` acción `DICTADO_TRANSCRITO` con `metadatos` JSONB (`{ modo: 'whisper', duracion_seg, idioma, especialidad }`.

#### Backend — Router `backend/app/routers/voice.py` (nuevo)

| Método | Ruta | Roles | Descripción |
|---|---|---|---|
| POST | `/voice/transcribir` | autenticado | Sube audio multipart, retorna `{ texto, segmentos, idioma }`. |
| POST | `/voice/extraer` | autenticado | Recibe `{ texto, especialidad }` y retorna campos sugeridos para la ficha. |

#### Config (`backend/app/config.py`) — nuevas variables

```python
VOICE_MODE_DEFAULT: str = "web_speech"          # "web_speech" o "whisper"
WHISPER_URL: str = "http://whisper:8000/asr"
WHISPER_TIMEOUT: int = 120                       # seg, transcripciones largas
WHISPER_ENABLED: bool = True
VOZ_AUDIT_LOG: bool = True                       # registrar DICTADO_TRANSCRITO
```

### 9.5. Extracción Automática de Datos por Especialidad

Servicio backend `voice_service.py::extraccion_datos_clinicos(texto, especialidad)` aplicado tanto en modo A (post-procesado cliente) como en modo B (servidor):

| Especialidad | Campos extraídos |
|---|---|
| **Ginecología y Obstetricia** | `motivo_consulta`, `enfermedad_actual` (descripción de síntomas actuales), `gesta`, `para`, `abortos`, `cesareas`, `hijos_vivos`, `menarquia`, `ciclos_menstruales`, `metodo_anticonceptivo`, `vacunacion_vph`, `citologia_vph_hallazgo`, `salud_sexual.anamnesis`, `examen_pelvico` (búsqueda de hallazgos), `diagnosticos` (sugerencia CIE-10). |
| **Mastología** | `motivo_consulta`, `antecedentes_familiares_cancer`, hallazgos del `mastograma_data` por cuadrante (palabras clave localización/consistencia), `birads_*` si el especialista lo verbaliza, `inmunohistoquimica` (ER/PR/HER2/Ki-67), `plan_manejo`. |
| **Cirugía General** | `motivo_consulta`, signos vitales (PA/FC/temp), `examen_abdominal` (signos peritoneales por nombre), `asa` (escucha "ASA II/III"), `charlson_comorbilidades`, `procedimiento_planeado`, `tecnica_anestesia`. |

**Implementación**: regex + heurísticas MVP. Evolución futura: prompt con LLM local (ej. Llama 3) para extracción más abstracta. **Privacidad on-premise**: nunca se envía el texto a servicios externos.

### 9.6. Auditoría de Voz

- Nueva acción `DICTADO_TRANSCRITO` en `ACCIONES_ENUM` (`models/audit_log.py`).
- Recurso: `"consulta"` (o especialidad si se prefiere más granularidad).
- `metadatos`: `{ modo, bytes, duracion_seg, idioma, campos_extraidos: [...], especialidad }`.
- **Nunca** registrar la transcripción literal del texto audio (solo metadatos), para minimizar riesgo de datos sensibles en la bitácora.

### 9.7. Persistencia de la Conversación y Transcripción

Nuevos campos en **todas las tablas de especialización** (Mastología, Cirugía, Gineco/Obstétrica) siguen el mismo patrón ya usado en la sección 5 del formato Gineco/Obstétrico:

| Campo | Tipo | Contenido |
|---|---|---|
| `notas_dictado` | Text | Transcripción literal (editable, el médico revisa antes de firmar). |
| `transcripcion_ia` | JSONB | Estructura `{ texto_estructurado, campos_extraidos, modo, timestamp, idioma }` poblada por el subsistema. |

Para Mastología y Cirugía se añadirán estas dos columnas vía migración `002`. En Ginecología y Obstetricia ya vienen incluidas en el modelo propuesto (sección 4.2).

### 9.8. Frontend del Subsistema de Voz

**Store**: `frontend/src/stores/voiceStore.ts` (patrón sin `persist` middleware, lectura de preferencias vía `utils/storage.ts`):

```ts
interface VoiceState {
  modo: 'web_speech' | 'whisper';
  escuchando: boolean;
  pausado: boolean;
  soportado: boolean;
  idioma: VoiceLang;
  transcriptInterim: string;
  transcriptFinal: string;
  error: string | null;
  grabandoDesde: Date | null;
  setModo: (m: 'web_speech' | 'whisper') => void;
  iniciar: () => Promise<void>;
  pausar: () => void;
  reanudar: () => void;
  detener: () => Promise<{texto: string; campos?: Record<string,unknown>}>;
  limpiar: () => void;
}
```

**Captura en modo Whisper** (frontend): `MediaRecorder` con `getUserMedia({ audio: true })` graba chunks `webm/opus`, una vez detenido se envía como `multipart/form-data` a `/api/v1/voice/transcribir`. **Requisito**: extender `services/api.ts` con método `postAudio(path: string, blob: Blob): Promise<T>` que NO imponga `Content-Type` (lo setea el browser con boundary del `FormData`).

**Componentes** (`frontend/src/components/voice/`):

| Componente | Función |
|---|---|
| `VoiceButton.tsx` | Botón micrófono con estados `idle` / `recording` (rojo pulsante) / `paused` / `processing`. Props: `especialidad`, `onTranscript(texto)`, `onCamposExtracted(campos)`. Usa `useVoiceStore`. |
| `VoiceModeToggle.tsx` | Toggle "Rápido / Preciso", persiste en `localStorage`. |
| `TranscriptOverlay.tsx` | Panel inferior tipo "subtítulos en vivo" con `transcriptInterim` (gris) + `transcriptFinal` (negro). Editable. Botón "Insertar en campo". |
| `VoiceConfigDialog.tsx` | Cambia idioma (`es-VE` por defecto), activa/desactiva Whisper, prueba micrófono. |

**Integración en cada formulario de especialidad**: junto a los `<textarea>` de los campos largos (`motivo_consulta`, `enfermedad_actual`, `plan_manejo`, `examen_*`, `notas_dictado`, `informe_generado`) se añade `<VoiceButton especialidad="..." onTranscript={(t) => setCampo(t)} />`. El `<TranscriptOverlay>` se muestra en la parte inferior del formulario mientras `useVoiceStore.escuchando === true`.

### 9.9. Integración en el Flujo de Consulta (Resumen UX)

```
[Selección de especialidad]
        ↓
[Formulario de consulta — Mastología / Cirugía / Ginecología]
        ↓
   ┌────────────────────────────────────────┐
   │ VoiceModeToggle: [Rápido] [Preciso]     │
   │ VoiceButton: 🔴 Grabar dictado          │
   │   ◐ Interim: "paciente refiere dolor…" │   ← Transcripción en tiempo real
   │   ◗ Final:  "Paciente refiere dolor…"  │
   │                                         │   
   │ Al detener:                              │
   │   → texto → TranscriptOverlay (editable) │   ← El médico revisa
   │   → extracción automática                │
   │   → campos extraídos sugeridos           │   ← El médico confirma/ajusta
   │   → poblar campos de la ficha            │
   └────────────────────────────────────────┘
        ↓
[Guardar consulta]  →  transcripcion_ia + notas_dictado persistidos
        ↓
[Firma + PDF]
```

### 9.10. Privacidad y Conformidad

- **On-premise estricto**: Whisper corre en la red `hce_back` interna; nunca se expone fuera de Docker. Web Speech API, aunque corre en el navegador, **degrada correctamente offline** (modo Whisper exclusivo en entornos sin internet).
- **Consentimiento de grabación**: aviso visible "La consulta puede ser transcrita por voz para completar el registro clínico" — el paciente confirma. Se documenta en `audit` con acción `CONSULTA_CREADA` y `metadatos.con_dictado: true`.
- **No almacenamiento de audio**: descartar `Blob` tras transcribir. El archivo de conversación se persiste **únicamente como texto estructurado** en `notas_dictado` + `transcripcion_ia`.
- **HIPAA / Ley 1581 CO / GDPR**: al ser on-premise y procesar datos clínicos en infraestructura propia, se minimiza el riesgo de transferencia internacional. El audit log inmutable permite trazabilidad completa del uso del subsistema.

---

## 10. Subsistema de Adjuntos de Imagenología e Imágenes en Consulta (Transversal a Todas las Especialidades)

### 10.1. Objetivo y Alcance

El especialista debe poder **adjuntar imágenes o archivos de imagenología** a la consulta de cualquier especialidad (Mastología, Cirugía General, Ginecología y Obstetricia) cuando lo considere pertinente. Esto complementa la integración actual con el PACS Orthanc (reservada a estudios DICOM formales) cubriendo casos como:

- Fotografías de lesiones / heridas / piel.
- Capturas colposcópicas, ecográficas o de exploraciones físicas (cuando no se cuenta con el DICOM original).
- Radiografías / documentos escaneados no digitalizados en DICOM.
- Firmas	escaneadas de consentimientos informados.
- Resultados de laboratorio / informes externos en formato imagen o PDF.

Cada adjunto se asocia 1:N a la `consulta` (no a la tabla de especialización), porque **una consulta tiene un único tipo de especialidad** y el adjunto hereda automáticamente la especialidad del padre. De esta forma, cualquier especialidad ya creada o futura obtiene la capacidad de adjuntos sin tocar su schema.

### 10.2. Modelo SQLAlchemy: `AdjuntoConsulta`

**Archivo:** `backend/app/models/models.py` (nueva clase, junto a `EstudioDICOM`)

```python
from sqlalchemy import String, Text, BigInteger, DateTime, ForeignKey, Enum as SAEnum
from sqlalchemy.dialects.postgresql import UUID, JSONB, LargeBinary
from sqlalchemy.orm import Mapped, mapped_column, relationship

class AdjuntoConsulta(Base, TimestampMixin):
    """
    Archivo adjunto (imagen o imagenología) de una consulta.
    Transversal a todas las especialidades — asociado a consultas.id.
    """
    __tablename__ = "adjuntos_consulta"

    id: Mapped[uuid.UUID] = mapped_column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    id_consulta: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("consultas.id", ondelete="CASCADE"), nullable=False, index=True
    )
    id_medico: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("usuarios.id", ondelete="RESTRICT"), nullable=False
    )

    # ── Identificación del archivo ───────────────────────
    nombre_original: Mapped[str] = mapped_column(String(255))
    mime_type: Mapped[str] = mapped_column(String(100), comment="image/png, image/jpeg, application/pdf, ...")
    categoria: Mapped[str] = mapped_column(
        SAEnum(
            "imagenologia", "fotografia_clinica", "colposcopia",
            "ecografia", "radiografia", "documento", "firma_consentimiento",
            "laboratorio", "otro",
            name="categoria_adjunto_enum",
        ),
        nullable=False,
        comment="Clasificación del adjunto para filtrado y normas de retención",
    )
    descripcion: Mapped[str | None] = mapped_column(String(500), comment="Descripción clínica del adjunto")

    # ── Contenido y storage ──────────────────────────────
    # Estrategia A (default): binario en BD — on-premise, sin FS distribuido.
    # Estrategia B (futura): referenciar volumen NFS / S3 on-prem.
    archivo_bin: Mapped[bytes] = mapped_column(LargeBinary, comment="Bytes del archivo (on-premise)")
    tamano_bytes: Mapped[int] = mapped_column(BigInteger, comment="Tamaño en bytes (límite configuable)")
    checksum_sha256: Mapped[str] = mapped_column(String(64), comment="Hash para integridad y dedupe futuro")

    # ── Metadatos clínicosopcionales ──────────────────────
    metadatos_clinicos: Mapped[dict | None] = mapped_column(
        JSONB, comment="Ej: { cuadrante, lateralidad, fecha_estudio } según categoría"
    )

    # ── Desactivación (jamás borrado físico) ─────────────
    activo: Mapped[bool] = mapped_column(default=True)

    # ── Relación ──────────────────────────────────────────
    consulta: Mapped[Consulta] = relationship("Consulta", back_populates="adjuntos")
```

**Nueva relación en `Consulta`** (`models.py`, dentro de la clase `Consulta`):

```python
adjuntos: Mapped[list[AdjuntoConsulta]] = relationship(
    "AdjuntoConsulta", back_populates="consulta",
    order_by="AdjuntoConsulta.created_at.desc()", cascade="all, delete-orphan"
)
```

**Registro en `models/__init__.py`**: añadir `AdjuntoConsulta` a imports y `__all__`.

### 10.3. Configuración

`backend/app/config.py` — nuevas variables:

```python
# ── Adjuntos de consulta ───────────────────────────────
ADJUNTOS_MAX_TAMANO_MB: int = 25               # límite por archivo
ADJUNTOS_MAX_POR_CONSULTA: int = 20            # límite por consulta
ADJUNTOS_MIMES_PERMITIDOS: list[str] = [
    "image/png", "image/jpeg", "image/webp",
    "application/pdf",
    "image/dicom",                               # .dcm suelto (sin pasar por Orthanc)
]
ADJUNTOS_STORAGE: str = "db"                    # "db" | "volume" (futuro NFS/S3)
# ADJUNTOS_VOLUME_PATH: str = "/data/adjuntos"  # si STORAGE=volume
```

### 10.4. Schema Pydantic (`backend/app/schemas/adjunto.py`, nuevo)

```python
class AdjuntoConsultaMetadata(BaseModel):
    """Metadatos clínicos opcionales del adjunto."""
    cuadrante: Optional[str] = None
    lateralidad: Optional[str] = None
    fecha_estudio: Optional[datetime] = None
    hallazgo: Optional[str] = None

class AdjuntoUploadResponse(BaseModel):
    """Respuesta tras subir un adjunto."""
    id: uuid.UUID
    id_consulta: uuid.UUID
    nombre_original: str
    mime_type: str
    categoria: str
    tamano_bytes: int
    descripcion: Optional[str] = None
    metadatos_clinicos: Optional[dict] = None
    checksum_sha256: str
    creado_por: str
    created_at: datetime

class AdjuntoConsultaResponse(BaseModel):
    """Respuesta cuando se lista o se obtiene la info de un adjunto (sin binario)."""
    id: uuid.UUID
    id_consulta: uuid.UUID
    nombre_original: str
    mime_type: str
    categoria: str
    descripcion: Optional[str] = None
    metadatos_clinicos: Optional[dict] = None
    tamano_bytes: int
    checksum_sha256: str
    activo: bool
    creado_por: Optional[str] = None
    created_at: datetime

class AdjuntoUpdateRequest(BaseModel):
    """Actualización parcial: solo metadatos/descripción (no binario)."""
    descripcion: Optional[str] = Field(None, max_length=500)
    categoria: Optional[str] = None
    metadatos_clinicos: Optional[AdjuntoConsultaMetadata] = None
```

### 10.5. Router: `backend/app/routers/adjuntos.py` (nuevo)

| Método | Ruta | Roles | Descripción |
|---|---|---|---|
| POST | `/adjuntos/consultas/{id_consulta}` | `MEDICO_*`, `ARQUITECTO_SISTEMA` | Sube un archivo como `multipart/form-data` (campo `file`). Crea `AdjuntoConsulta`, valida MIME, límite tamaño y límite por consulta. Calcula SHA-256. |
| GET | `/adjuntos/consultas/{id_consulta}` | autenticado | Lista metadatos de los adjuntos de una consulta (sin bytes). |
| GET | `/adjuntos/{id_adjunto}` | autenticado | Descarga el binario (`StreamingResponse` con `Content-Type` del MIME y `Content-Disposition: attachment; filename="..."`). Auditoría con `INFORME_DESCARGADO` (o nueva acción `ADJUNTO_DESCARGADO`). |
| GET | `/adjuntos/{id_adjunto}/preview` | autenticado | Devuelve la imagen inline si es `image/*` (para vista previa en el formulario). Para `application/pdf` retorna el binario con `Content-Type: application/pdf`. |
| PATCH | `/adjuntos/{id_adjunto}` | `MEDICO_*`, `ARQUITECTO_SISTEMA` | Actualiza `descripcion`, `categoria` o `metadatos_clinicos`. No permite reemplazar el binario. |
| DELETE | `/adjuntos/{id_adjunto}` | `MEDICO_*`, `ARQUITECTO_SISTEMA` | Soft delete (`activo=false`); jamás borrado físico (normativa médica). Bloqueado si la consulta está firmada. |

**Validaciones del endpoint POST**:
1. Verifica que la `consulta` existe y `activa == True`.
2. Verifica que el usuario no está intentando adjuntar a una consulta ya firmada (regla similar a Cirugía con consentimiento: si `informe_firmado`, 409 Conflict "La consulta está firmada, no se pueden añadir adjuntos").
3. `file.size <= settings.ADJUNTOS_MAX_TAMANO_MB * 1024 * 1024`.
4. `file.content_type in settings.ADJUNTOS_MIMES_PERMITIDOS`.
5. `COUNT(adjuntos WHERE id_consulta = X AND activo) < settings.ADJUNTOS_MAX_POR_CONSULTA`.
6. Cálculo `checksum_sha256 = hashlib.sha256(archivo_bytes).hexdigest()`.
7. Auditoría: acción existente `DICOM_ASOCIADO` reutilizada con `recurso="adjunto"` **o** nueva acción `ADJUNTO_CREADO` (ver 10.6).

**Registro en `main.py`**: añadir `adjuntos` a imports + `app.include_router(adjuntos.router, prefix=PREFIX)`.

### 10.6. Auditoría

Opciones para auditoría (elegida: **añadir dos acciones al enum**):

```python
# En models/audit_log.py → AccionAudit
ADJUNTO_CREADO     = "ADJUNTO_CREADO"
ADJUNTO_DESCARGADO = "ADJUNTO_DESCARGADO"
ADJUNTO_ELIMINADO  = "ADJUNTO_ELIMINADO"

# En ACCIONES_ENUM añadir las 3 nuevas constantes.
```

`metadatos` del evento:
- `ADJUNTO_CREADO`: `{ id_consulta, nombre_original, mime_type, categoria, tamano_bytes, checksum_sha256 }`.
- `ADJUNTO_DESCARGADO`: `{ id_adjunto, mime_type }`.
- `ADJUNTO_ELIMINADO`: `{ id_adjunto, id_consulta, motivo }`.

**Recurso**: `"adjunto"` añadido a `RECURSOS_ENUM` (`audit_log.py`):
```python
RECURSOS_ENUM = (
    "sistema", "paciente", "consulta",
    "mastologia", "cirugia_general", "ginecologia_obstetricia",
    "dicom", "adjunto", "informe", "usuario", "audit_log",
)
```

### 10.7. Migración `002`

La migración `002_ginecologia_voz_adjuntos.py` cubre ahora tres frentes (Ginecología, Voz, Adjuntos):

1. `CREATE TYPE categoria_adjunto_enum AS ENUM ('imagenologia', 'fotografia_clinica', 'colposcopia', 'ecografia', 'radiografia', 'documento', 'firma_consentimiento', 'laboratorio', 'otro')`.
2. `CREATE TABLE adjuntos_consulta (...)` con FK a `consultas.id` (CASCADE) y `usuarios.id` (RESTRICT), índice `idx_adj_consulta` y `idx_adj_medico`.
3. `ALTER TYPE especialidad_enum ADD VALUE 'Ginecología y Obstetricia'`.
4. `ALTER TYPE rol_usuario_enum ADD VALUE 'MEDICO_GINECO_OBSTETRICIA'`.
5. `ALTER TYPE recurso_audit_enum ADD VALUE 'ginecologia_obstetricia'`, `ALTER TYPE recurso_audit_enum ADD VALUE 'adjunto'`.
6. `ALTER TYPE accion_audit_enum ADD VALUE 'ADJUNTO_CREADO'`, `ALTER TYPE accion_audit_enum ADD VALUE 'ADJUNTO_DESCARGADO'`, `ALTER TYPE accion_audit_enum ADD VALUE 'ADJUNTO_ELIMINADO'`, `ALTER TYPE accion_audit_enum ADD VALUE 'DICTADO_TRANSCRITO'`.
7. `ALTER TABLE consultas_mastologia ADD COLUMN notas_dictado TEXT, ADD COLUMN transcripcion_ia JSONB;`
8. `ALTER TABLE consultas_cirugia_general ADD COLUMN notas_dictado TEXT, ADD COLUMN transcripcion_ia JSONB;`
9. `CREATE TABLE consultas_ginecologia_obstetricia (...)` + sus 4 enums nuevos.
10. Trigger `update_updated_at_adjuntos_consulta`.

**Downgrade**: drop de tablas + `DROP TYPE` de los enums creados (`categoria_adjunto_enum` y los 4 gineco). Los valores añadidos por `ALTER TYPE ADD VALUE` **no se pueden eliminar** en PostgreSQL (es una limitación documentada); el downgrade queda anotado y no es destructivo (los valores son superset, no rompen la BD).

### 10.8. Frontend del Subsistema de Adjuntos

**Tipos** (`frontend/src/types.ts`):
- `CategoriaAdjunto = 'imagenologia' | 'fotografia_clinica' | 'colposcopia' | 'ecografia' | 'radiografia' | 'documento' | 'firma_consentimiento' | 'laboratorio' | 'otro'`.
- `interface AdjuntoConsulta { id; id_consulta; nombre_original; mime_type; categoria; descripcion?; metadatos_clinicos?; tamano_bytes; checksum_sha256; activo; creado_por?; created_at }`.

**API** (`frontend/src/services/api.ts`):
```ts
async function subirAdjuntoConsulta(idConsulta: string, file: File, categoria: CategoriaAdjunto, descripcion?: string): Promise<AdjuntoConsulta>
async function listarAdjuntosConsulta(idConsulta: string): Promise<AdjuntoConsulta[]>
async function descargarAdjunto(idAdjunto: string): Promise<Blob>          // window.open(`/api/v1/adjuntos/${id}`) alt.
async function previewAdjunto(idAdjunto: string): Promise<string>          // object URL
async function actualizarAdjunto(idAdjunto: string, payload: AdjuntoUpdateRequest): Promise<AdjuntoConsulta>
async function eliminarAdjunto(idAdjunto: string): Promise<void>
```
El método `subirAdjuntoConsulta` usará el nuevo `postFormData(path, formData)` (mismo requisito que el audio de Whisper: no fijar `Content-Type`).

**Componentes** (`frontend/src/components/adjuntos/`):
| Componente | Función |
|---|---|
| `AdjuntosUploader.tsx` | Zona drag-and-drop + botón explorar. Props `idConsulta`, `especialidad`, `onAdjuntoSubido(adjunto)`. Valida MIME/tamaño client-side antes de subir. Categoría por defecto según `especialidad` (ej. Mastología → `imagenologia`, Gineco → `ecografia`, Cirugía → `fotografia_clinica`). |
| `AdjuntosGrid.tsx` | Galería de thumbnails para `image/*` + íconos por MIME para PDF/documentos. Click → `previewAdjunto`. Hover → acciones "Editar", "Eliminar". |
| `AdjuntoPreviewModal.tsx` | Modal con la imagen/PDF a tamaño grande + panel de metadatos editables (descripción, categoría, metadatos_clínicos). |
| `AdjuntoCategoriaBadge.tsx` | Badge de color por categoría (estilo `Card` con variantes). |

**Integración en cada página de especialidad**: en `ConsultaMastologiaPage`, `ConsultaCirugiaPage`, `ConsultaGinecologiaPage` y `ConsultaDetallePage` se añade una nueva `<Seccion titulo="Imágenes y adjuntos">` conteniendo `<AdjuntosUploader idConsulta={id} especialidad={esp} />` + `<AdjuntosGrid adjuntos={...} />`. Solo se habilita la subida si `!consulta.informe_firmado`; en consultas firmadas el grid es solo lectura.

**Integración en `PacienteDetallePage`**: el timeline muestra un badge por consulta con la cantidad de adjuntos (`📎 3`) e icono de la primera categoría, accesible desde el detalle de la consulta.

### 10.9. Seguridad y Cumplimiento

- **Soft delete obligatorio**: ningún adjunto se borra físicamente; al marcar `activo=false` queda trazado en auditoría. Cumple con retención mínima de historias clínicas (10 años en la mayoría de jurisdicciones).
- **On-premise**: el binario vive dentro de PostgreSQL (volumen Docker persistente de `postgres`). No hay transferencia a servicios externos.
- **Checksum SHA-256**: garantiza integridad y permite detectar corrupción/tampering en audits futuros.
- **Acceso por JWT**: todos los endpoints requieren token; los de escritura requieren rol médico; la descarga queda logueada en auditoría.
- **Bloqueo en consultas firmadas**: los adjuntos no se pueden añadir, modificar ni "eliminar" una vez firmado el informe — el registro queda inmutable.
- **No EXIF automático**: el frontend no reenvía metadatos EXIF al servidor salvo los validados en `metadatos_clinicos`. Opcional: en el futuro podríamos limpiar EXIF en el backend para evitar fugas de GPS del dispositivo del médico.

### 10.10. Consideraciones de Rendimiento

- Para MVP se elige **LargeBinary en PostgreSQL** (ventaja: atomicidad transaccional, simplicidad operativa, sin NFS/S3). Para volúmenes > 100 GB se migrará a `ADJUNTOS_STORAGE = "volume"` con path en `/data/adjuntos/{yyyy}/{mm}/{uuid}` y solo metadatos en BD.
- Las consultas que listan adjuntos siempre excluyen `archivo_bin` (SELECT explícito de columnas) para no cargar los bytes.
- El límite de 25 MB por archivo (`ADJUNTOS_MAX_TAMANO_MB`) protege el payload HTTP y el tamaño de la BD. 20 adjuntos por consulta (`ADJUNTOS_MAX_POR_CONSULTA`) cubre el caso clínico típico sin abrir la puerta a abuso.

---

## 11. Plan de Implementación por Fases

### Fase 4.1 — Backend Ginecología y Obstetricia (sin voz ni adjuntos)
1. Extender enums y rol (`usuario.py`, migración `002`).
2. Crear `ConsultaGinecologiaObstetricia` en `models.py` + registro en `__init__.py` + relación en `Consulta`.
3. Schema en `consulta.py` con validaciones clínicas (Edad Gestacional, O-RADS, FIGO, IMC).
4. Router `consultas_ginecologia.py` (5 endpoints) + registro en `main.py`.
5. Servicios clínicos en `clinical_services.py` (EG, O-RADS, FIGO, IMC) + tests embebidos.
6. Endpoint de reporte PDF en `reportes.py`.
7. Recurso de audit `ginecologia_obstetricia` + rol `MEDICO_GINECO_OBSTETRICIA` en `schemas/auth.py`.
8. `pytest --cov=app` y `docker compose exec backend alembic upgrade head`.

### Fase 4.2 — Backend Subsistema de Adjuntos de Imagenología/Imágenes
9. Modelo `AdjuntoConsulta` en `models.py` + relación `adjuntos` en `Consulta` + registro en `__init__.py`.
10. Config en `config.py` (`ADJUNTOS_MAX_TAMANO_MB`, `ADJUNTOS_MAX_POR_CONSULTA`, `ADJUNTOS_MIMES_PERMITIDOS`, `ADJUNTOS_STORAGE`).
11. Schema `adjunto.py` (`AdjuntoUploadResponse`, `AdjuntoConsultaResponse`, `AdjuntoUpdateRequest`, `AdjuntoConsultaMetadata`).
12. Router `adjuntos.py` (6 endpoints: subir, listar, descargar, preview, patch, soft-delete).
13. Acciones audit `ADJUNTO_CREADO`, `ADJUNTO_DESCARGADO`, `ADJUNTO_ELIMINADO` + recurso `adjunto` en `audit_log.py`.
14. Registro del router en `main.py`.
15. Migración `002`: `CREATE TABLE adjuntos_consulta` + `CREATE TYPE categoria_adjunto_enum` + `ALTER TYPE` para acciones y recurso.
16. `pytest --cov=app`.

### Fase 4.3 — Backend Subsistema de Voz
17. Añadir contenedor `whisper` a `docker-compose.yml` + red `hce_back`.
18. Variables en `config.py` (`VOICE_MODE_DEFAULT`, `WHISPER_*`).
19. Servicio `voice_service.py` (transcripción + extracción por especialidad).
20. Router `voice.py` (endpoints `/voice/transcribir` y `/voice/extraer`).
21. Acción audit `DICTADO_TRANSCRITO` migrada vía `ALTER TYPE`.
22. Migración `002` añade `notas_dictado` + `transcripcion_ia` a `consultas_mastologia` y `consultas_cirugia_general`.

### Fase 4.4 — Frontend Ginecología y Obstetricia
23. Tipos en `types.ts`, endpoints en `api.ts`, corrección `obtenerReporteUrl`.
24. `ConsultaGinecologiaPage.tsx` siguiendo el patrón de `ConsultaMastologiaPage`.
25. Modificar `App.tsx` rutas, `DashboardPage.tsx` tarjeta, `Header.tsx` `getRolLabel`.
26. Modificar `PacienteDetallePage.tsx` (Promise.all, filtro, botón, rama timeline).
27. Modificar `ConsultaDetallePage.tsx` (switch por especialidad en lugar de bisect).
28. Refactor `Seccion` → `components/ui/Section.tsx` reutilizable en 3 especialidades.
29. Componente clínico `PelvisDiagrama.tsx`.

### Fase 4.5 — Frontend Subsistema de Adjuntos
30. Tipos `AdjuntoConsulta` y `CategoriaAdjunto` en `types.ts`.
31. Endpoints en `api.ts` (`subirAdjuntoConsulta`, `listarAdjuntosConsulta`, `descargarAdjunto`, `previewAdjunto`, `actualizarAdjunto`, `eliminarAdjunto`) + extender `api.ts` con `postFormData`.
32. `components/adjuntos/` (`AdjuntosUploader`, `AdjuntosGrid`, `AdjuntoPreviewModal`, `AdjuntoCategoriaBadge`).
33. Integrar `AdjuntosUploader` + `AdjuntosGrid` en `ConsultaMastologiaPage`, `ConsultaCirugiaPage`, `ConsultaGinecologiaPage` y `ConsultaDetallePage` (solo lectura si firmado).
34. Badge de adjuntos (`📎 N`) en el timeline de `PacienteDetallePage`.
35. `npm run build && npm run lint`.

### Fase 4.6 — Frontend Subsistema de Voz
36. `types/voice.d.ts` tipos SpeechRecognition.
37. `utils/speech.ts` wrapper Web Speech API.
38. `stores/voiceStore.ts`.
39. `components/voice/` (`VoiceButton`, `VoiceModeToggle`, `TranscriptOverlay`, `VoiceConfigDialog`).
40. Extender `api.ts` con `postAudio` para multipart.
41. Integrar `VoiceButton` en los 3 formularios de especialidad (`ConsultaMastologiaPage`, `ConsultaCirugiaPage`, `ConsultaGinecologiaPage`) y en `ConsultaDetallePage` para el campo `informe_generado`.
42. `npm run build && npm run lint`.

### Fase 4.7 — Validación y Documentación
43. `pytest --cov=app` cobertura > 85% en nuevos routers.
44. `npm run build` (sin errores de TS estricto) + `eslint` limpio.
45. `docker compose up -d` smoke test end-to-end con admin.
46. Actualizar `AGENTS.md` (estado de Fase 4 a ✅, nuevo módulo Gineco + Voz + Adjuntos).

---

## 12. Riesgos y Mitigaciones

| Riesgo | Mitigación |
|---|---|
| Enum PostgreSQL inmutable — fallos al añadir valores | Usar `ALTER TYPE ... ADD VALUE` en migración; no recrear el enum (rompería filas existentes). |
| Compatibilidad navegador (Web Speech API) | Detección de feature + fallback a Whisper; tooltip informativo; documentar navegadores soportados (Chrome/Edge). |
| Precisión de Whisper en español médico | Modelo `medium` mínimo; tuning con glosario local opcional; siempre editable por el médico antes de firmar. |
| Privacidad del audio | On-premise; no persistir audio; audit de uso sin transcripción literal; consentimiento explícito del paciente. |
| Casting `as any` en frontend | Tipar fuertemente los endpoints de Ginecología y Adjuntos desde el inicio, evitando heredar la deuda técnica de Mastología/Cirugía. |
| Tamaño de `ConsultaGinecologiaPage.tsx` (~800 líneas) | Refactor `Seccion` y futura migración a `react-hook-form`/`zod` cuando el stack lo permita (no bloqueante en Fase 4). |
| Exposición accidental de Whisper fuera de Docker | Bind `127.0.0.1:8001` y red `hce_back` interna; nginx nunca hace proxy a `/voice/*` interno (el backend media). |
| Crecimiento excesivo de la BD por adjuntos binarios | Límite `ADJUNTOS_MAX_TAMANO_MB=25` y `ADJUNTOS_MAX_POR_CONSULTA=20`; SELECT siempre excluye `archivo_bin`; opción futura `ADJUNTOS_STORAGE=volume` para volúmenes grandes. |
| Subida de archivos maliciosos o MIME falsificado | Validar `Content-Type` contra allowlist `ADJUNTOS_MIMES_PERMITIDOS`; recalcular SHA-256 en el backend; NEVER confiar en la extensión del archivo ni en el MIME declarado solo por el cliente (usar `python-magic` de需追加 si se quiere sniffado profundo). |
| Fuga de metadatos EXIF (GPS del dispositivo del médico) | Considerar la limpieza de EXIF en el backend en una fase posterior; no reenviar EXIF al modelo de datos salvo `metadatos_clinicos` validados. |
| Acceso a adjuntos de pacientes ajenos | Endpoints validan que la `Consulta` existe y `activa=True`; JWT decesiona el usuario y se loguea en auditoría; en futuras fases, reglas por paciente/rol. |

---

## 13. Resumen de Archivos a Tocar / Crear

### Backend (nuevos)
- `backend/app/models/models.py` — clase `ConsultaGinecologiaObstetricia`, clase `AdjuntoConsulta` + relaciones en `Consulta`.
- `backend/app/models/__init__.py` — registro de `ConsultaGinecologiaObstetricia` y `AdjuntoConsulta`.
- `backend/app/models/usuario.py` — `MEDICO_GINECO_OBSTETRICIA`.
- `backend/app/models/audit_log.py` — recurso `ginecologia_obstetricia`, recurso `adjunto`, acciones `DICTADO_TRANSCRITO`, `ADJUNTO_CREADO`, `ADJUNTO_DESCARGADO`, `ADJUNTO_ELIMINADO`.
- `backend/app/schemas/consulta.py` — schemas de Ginecología.
- `backend/app/schemas/adjunto.py` (nuevo) — `AdjuntoUploadResponse`, `AdjuntoConsultaResponse`, `AdjuntoUpdateRequest`, `AdjuntoConsultaMetadata`.
- `backend/app/routers/consultas_ginecologia.py` — 5 endpoints.
- `backend/app/routers/adjuntos.py` (nuevo) — 6 endpoints.
- `backend/app/routers/voice.py` — 2 endpoints.
- `backend/app/routers/reportes.py` — endpoint PDF Ginecología.
- `backend/app/services/clinical_services.py` — EG, O-RADS, FIGO, IMC + tests.
- `backend/app/services/voice_service.py` — Whisper + extracción.
- `backend/app/config.py` — `VOICE_*`, `WHISPER_*`, `ADJUNTOS_*`.
- `backend/app/main.py` — registro de routers (`consultas_ginecologia`, `adjuntos`, `voice`).
- `backend/migrations/versions/002_ginecologia_voz_adjuntos.py` — tabla gineco, tabla adjuntos, enums, columnas en tablas existentes.

### Backend (modificados)
- `backend/app/schemas/auth.py` — añadir rol `MEDICO_GINECO_OBSTETRICIA` en Literales.

### Frontend (nuevos)
- `frontend/src/pages/ConsultaGinecologiaPage.tsx`
- `frontend/src/components/clinical/PelvisDiagrama.tsx`
- `frontend/src/components/ui/Section.tsx` (extraído de patrón duplicado)
- `frontend/src/components/adjuntos/AdjuntosUploader.tsx`
- `frontend/src/components/adjuntos/AdjuntosGrid.tsx`
- `frontend/src/components/adjuntos/AdjuntoPreviewModal.tsx`
- `frontend/src/components/adjuntos/AdjuntoCategoriaBadge.tsx`
- `frontend/src/components/voice/VoiceButton.tsx`
- `frontend/src/components/voice/VoiceModeToggle.tsx`
- `frontend/src/components/voice/TranscriptOverlay.tsx`
- `frontend/src/components/voice/VoiceConfigDialog.tsx`
- `frontend/src/utils/speech.ts`
- `frontend/src/stores/voiceStore.ts`
- `frontend/src/types/voice.d.ts`

### Frontend (modificados)
- `frontend/src/types.ts` — `Rol`, `Especialidad`, `TipoConsulta`, `ConsultaGinecologia`, `AdjuntoConsulta`, `CategoriaAdjunto`.
- `frontend/src/services/api.ts` — endpoints Ginecología, Adjuntos + `postAudio/postFormData`; corregir `obtenerReporteUrl`.
- `frontend/src/App.tsx` — rutas `/ginecologia` y `/pacientes/:idPaciente/ginecologia`.
- `frontend/src/pages/DashboardPage.tsx` — tarjeta Ginecología.
- `frontend/src/pages/PacienteDetallePage.tsx` — Promise.all, filtro, botón, rama timeline + badge adjuntos.
- `frontend/src/pages/ConsultaDetallePage.tsx` — switch por especialidad + VoiceButton en informe + sección Adjuntos.
- `frontend/src/pages/ConsultaMastologiaPage.tsx` — VoiceButton en campos largos + sección Adjuntos.
- `frontend/src/pages/ConsultaCirugiaPage.tsx` — VoiceButton en campos largos + sección Adjuntos.
- `frontend/src/components/Header.tsx` — `getRolLabel`.
- `frontend/package.json` — posiblemente `@types/dom-speech-recognition` (devDep).

### Infraestructura
- `docker-compose.yml` — contenedor `whisper` en red `hce_back`.
- `whisper/` (nuevo volumen persistente para modelos).
- `.env` — `WHISPER_*`, `VOICE_MODE_DEFAULT`, `ADJUNTOS_*`.

### Documentación
- `docs/propuesta_flujo_historia_clinica.md` (este archivo).
- `AGENTS.md` — flujo Gineco + Voz + Adjuntos, actualización de estado de Fase 4 ✅.
