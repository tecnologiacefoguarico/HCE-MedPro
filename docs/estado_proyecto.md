# 📊 Auditoría y Estado de Desarrollo — HCE-MedPro v2.0

**Sistema de Historia Clínica Electrónica | Mastología, Cirugía General y Ginecología-Obstetricia**  
_Documento vivo de memoria técnica y estado del proyecto. Mantener actualizado con cada cambio._

> **Última Actualización:** 2026-11-15  
> **Nivel de Madurez Global:** **~96%** (Fases 1, 2, 3, 4.1 a 4.9, 4.15 a 4.17 Completadas y Estabilizadas)  
> **Estado Operativo:** Producción Piloto / Listo para Despliegue Local Docker

---

## 📈 1. Resumen Ejecutivo de Avance

| Dimensión / Módulo                                |  Estado Técnico   | % Avance | Foco Actual / Capacidades                                                                                                                                           |
| :------------------------------------------------ | :---------------: | :------: | :------------------------------------------------------------------------------------------------------------------------------------------------------------------ |
| **Fase 1: Backend Core, BD & Auth**               |  🟢 **COMPLETO**  | **100%** | FastAPI asíncrono, SQLAlchemy 2.0, JWT (8h), Refresh Token rotativo (30d), AuditLog inmutable, bloqueo anti-fuerza bruta.                                           |
| **Fase 2: PACS & Servidor DICOM**                 | 🟢 **OPERATIVO**  | **95%**  | Orthanc 24.4 (puertos 4242 DICOM y 8042 HTTP) + OHIF Viewer v3.8 integrado via iframe con WADO-RS y herramientas diagnósticas (WW/WL, zoom, medición).              |
| **Fase 3: Frontend & UI Clínica**                 |  🟢 **COMPLETO**  | **95%**  | React 19 + TypeScript + Vite. Build de producción sin errores en 2.65s (bundle ~438 KB). Modo oscuro/claro, tokens accesibles.                                      |
| **Fase 4.1 - 4.3: Nuevos Subsistemas Backend**    |  🟢 **COMPLETO**  | **100%** | Módulo de Ginecología/Obstetricia, motor de Adjuntos (LargeBinary + soft-delete) y router de Voz (integrado a Whisper ASR).                                         |
| **Fase 4.4 - 4.6: Frontend Especialidades & Voz** |  🟢 **COMPLETO**  | **100%** | Pantalla de Ginecología, uploader/galería/preview modal de adjuntos, grabador y transcriptor de voz por micrófono.                                                  |
| **Fase 4.7 - 4.8: Estabilización End-to-End**     |  🟢 **COMPLETO**  | **100%** | Reparado import `LargeBinary`, validador de cédula y teléfono, buscador universal con `unaccent`, firma con confirmación explícita y auth query string en adjuntos. |
| **Fase 4.15: Enriquecimiento Clínico Mastología** |  🟢 **COMPLETO**  | **100%** | Campos de Enfermedad Actual, notas por mama en Mastograma, Eco Mamario, Mamografía, Nota Adicional BI-RADS y Antecedentes Oncológicos estructurados.                |
| **Fase 4.16: Integración Whisper en Formularios** |  🟢 **COMPLETO**  | **100%** | Componente `DictableField` interactivo con feedback de audio en tiempo real y dictado directo en notas de Mastología, Cirugía y Ginecología.                         |
| **Fase 4.17: Antecedentes Gineco-Obstétricos**   |  🟢 **COMPLETO**  | **100%** | Sección clínica de Antecedentes Personales, Quirúrgicos, v-NOTES (SEGO 2026), riesgo adherencial, interoperabilidad HL7/FHIR, detalle y reporte PDF oficial.        |
| **Fase 4.10 - 4.14: Certificación Enterprise**    | 🟡 **EN PROCESO** | **50%**  | Testing automatizado, simulacro de backups, observabilidad, métricas epidemiológicas y LLM clínico local.                                                           |

---

## 🗺️ 2. Arquitectura del Sistema y Flujo End-to-End

```mermaid
graph TD
    subgraph Cliente [Capa de Presentación Web]
        Browser["Navegador Clínico (HTTPS :443)"]
        UI_App["React 19 + Vite + TypeScript"]
        UI_Stores["Zustand: authStore / pacienteStore / voiceStore"]
        UI_PACS["OHIF Viewer v3.8 (Iframe DICOMweb)"]
    end

    subgraph Proxy [Nginx Reverse Proxy & TLS]
        Nginx["hce-nginx (TLS / Security Headers)"]
    end

    subgraph Backend [FastAPI Application :8000]
        API_Main["app/main.py (Lifespan + CORS + Handlers)"]
        API_Routers["Routers: auth / pacientes / mastologia / cirugia / ginecologia / adjuntos / pacs / reportes / voice"]
        API_Security["app/utils/security.py (JWT + Bcrypt + get_current_user_from_request)"]
        API_Services["clinical_services (BI-RADS/TNM/ASA/Naegele) / orthanc_service / voice_service"]
    end

    subgraph Interna [Red Interna Aislada Docker (hce_back)]
        DB_Postgres[("PostgreSQL 15 (Esquema 3 Capas: Paciente → Consulta → Especialidad)")]
        PACS_Orthanc["Orthanc PACS 24.4 (DICOM Port 4242 / Web Port 8042)"]
        ASR_Whisper["Whisper ASR Local (Port 9000 - Sin salida a WAN)"]
        Backup_Cron["hce-backup (pg_dump + orthanc sync 02:00 y 14:00)"]
    end

    Browser --> Nginx
    Nginx -->|/ (HTML/JS/CSS)| UI_App
    Nginx -->|/api/v1/| API_Main
    Nginx -->|/viewer/| UI_PACS
    Nginx -->|/dicom-web/| PACS_Orthanc

    UI_App --> UI_Stores
    UI_Stores -->|Fetch / Axios| API_Main

    API_Main --> API_Routers
    API_Routers --> API_Security
    API_Routers --> API_Services
    API_Routers -->|AsyncPG| DB_Postgres
    API_Routers -->|HTTP REST / WADO| PACS_Orthanc
    API_Routers -->|Audio Multipart| ASR_Whisper
```

### Ley Fundamental del Expediente Único (3 Capas)

1. **Capa 1 — Paciente:** `id_paciente`, `nro_expediente` (único, ej. `EXP-2026-0042`), `cedula_identidad` (única), nombres, fecha de nacimiento, sexo, contacto.
2. **Capa 2 — Consulta BASE:** `id_consulta`, `id_paciente`, `id_medico`, `fecha_consulta`, `especialidad`, `tipo_consulta`, `motivo_consulta`, `historia_clinica`, estado de firma digital.
3. **Capa 3 — Especialización Atómica:**
   - `consultas_mastologia`: Mastograma SVG, BI-RADS bilateral, TNM (AJCC 8va), IHQ, antecedentes oncológicos, enfermedad actual, eco/mamografía.
   - `consultas_cirugia_general`: Signos vitales, IMC, ASA, Charlson, examen abdominal por cuadrantes, plan quirúrgico, consentimiento informado.
   - `consultas_ginecologia_obstetricia`: G/P/A/C, FUR, Naegele, edad gestacional, O-RADS anexial, FIGO endometrial.

---

## 🔍 3. Estado de Funcionamiento por Módulo

### Módulo 1: Pacientes y Expediente Único Multi-Especialidad

- **Buscador Universal:** Búsqueda en tiempo real con debounce (250ms), insensible a acentos (`unaccent` en PostgreSQL) y normalización de cédulas con/sin puntos y guiones.
- **Validación Anticolisión de Cédula:** Endpoint de verificación reactiva en `onBlur` + Modal de alerta visual ultra-llamativo con resplandor rojo y bloqueo de duplicados.
- **Timeline Clínico Longitudinal:** Vista cronológica unificada de todas las consultas de todas las especialidades en una sola ficha del paciente.

### Módulo 2: Mastología & Oncología Mamaria

- **Mastograma Interactivo SVG:** 5 cuadrantes anatómicos por mama (CSO, CSI, CII, CIO, Retroareolar), editor de lesiones con tipo/tamaño/profundidad/fijación, y campo de observaciones libres por mama.
- **Motores Clínicos Determinísticos:**
  - **BI-RADS (0 a 6):** Evaluación bilateral con regla de predominio de la categoría más agresiva. Alerta obligatoria para categorías sospechosas (4A/4B/4C/5/6).
  - **TNM (AJCC 8.ª Edición):** Cálculo automático de estadio clínico (I a IV). Requiere biopsia confirmada.
  - **Inmunohistoquímica (IHQ):** Receptores RE/RP, HER2, Ki-67 y determinación de subtipo molecular (Luminal A, Luminal B, HER2 Enriquecido, Triple Negativo).
- **Campos Complementarios:** Enfermedad actual, notas detalladas de Eco Mamario y Mamografía, antecedentes oncológicos clasificados (mama 1.°/2.° grado y ovario/páncreas/próstata).

### Módulo 3: Cirugía General

- **Evaluación de Riesgo Quirúrgico:**
  - **Escala ASA (I a VI):** Alerta mandatoria y bloqueo preventivo para ASA IV-V si no se documenta evaluación anestesiológica formal.
  - **Índice de Comorbilidad de Charlson:** Cálculo ponderado de supervivencia estimada a 10 años.
- **Somatometría & Exploración:** Cálculo instantáneo de IMC y superficie corporal. Examen físico abdominal interactivo segmentado por cuadrantes.
- **Seguridad Quirúrgica:** Verificación de consentimiento informado firmado, profilaxis antibiótica y antitrombótica.

### Módulo 4: Ginecología y Obstetricia

- **Antecedentes Personales, Quirúrgicos e Informática Médica:**
  - Registro de Patologías Crónicas Relevantes.
  - Alergias estructuradas con selector toggle `Niega / Sí` y especificación de fármacos, látex u otros alérgenos.
  - Antecedentes Quirúrgicos Pélvicos/Abdominales y Estimación de Riesgo Adherencial (`Bajo`, `Moderado`, `Alto`).
  - Preferencia de Abordaje Quirúrgico con base en guías clínicas modernas: `v-NOTES (Evidencia SEGO 2026)`, `Laparoscopia`, `Cirugía Robótica (Histerectomía)`, `Minilaparotomía`.
  - Procedimientos Previos dictables.
  - Nota de Interoperabilidad HL7/FHIR: Mapeo conceptual a perfiles FHIR R4 (`Condition`, `AllergyIntolerance`, `Procedure`) para intercambio seguro.
- **Diagrama Pélvico Anatómico Interactivo (Examen Pélvico de Alta Fidelidad):**
  - Ilustración vectorial SVG de precisión anatómica (viewBox 800x560) con cuadrícula milimétrica médica de fondo.
  - Distinción cromática y volumétrica con gradientes dedicados para 8 zonas anatómicas: Útero/Miometrio, Cavidad Endometrial, Trompas de Falopio y Ovarios (Anexo Derecho e Izquierdo), Fondo de Saco de Douglas, Cuello Uterino (Cérvix/OCE), Canal Vaginal (mucosa y rugae) y Genitales Externos (Vulva, Introito y Periné).
  - 3 Modos de visualización con zoom dinámico (`Vista Completa`, `Pelvis Interna (Útero/Anexos)`, `Canal y Genitales Externos`).
  - Detección y feedback interactivo con halo de resplandor (`glow`), tooltip anatómico y marcadores/pins pulsantes con conteo de hallazgos.
  - Formulario de registro rápido con sugerencias clínicas contextuales por órgano, severidad (`Leve`, `Moderado`, `Severo`), tamaño estimado en mm y notas clínicas dictables con Whisper ASR (`DictableField`).
  - Persistencia estructurada en `consultas_ginecologia_obstetricia.examen_pelvico` (JSONB) y renderizado profesional en vista detallada y reporte oficial PDF.
- **Mastograma Interactivo (Hallazgos Clínicos):**
  - Incorporación del componente clínico `Mastograma` para registro interactivo por cuadrantes (CSE, CSI, CII, CIE, retroareolar), piel, pezón, simetría y observaciones adicionales independientes por mama.
  - Persistencia íntegra en la columna `consultas_ginecologia_obstetricia.examen_mamario` (JSONB).
- **Estudios Complementarios y Exámenes Especiales:**
  - Sección estructurada previa al Diagnóstico CIE-10 para registro de hallazgos observados en estudios de imagen y revisión directa.
  - Modalidades integradas con selectores directos: Ecografía, Ecografía Doppler, Resonancia magnética, Tomografía computarizada, Mamografía e Histerosalpingografía (HSG).
  - Campo descriptivo de hallazgos asistido por dictado por voz Whisper ASR (`DictableField`) y campo de fecha de realización.
  - Persistencia en `consultas_ginecologia_obstetricia.estudios_complementarios` (JSONB).
- **Obstetricia:** Cálculo de Edad Gestacional en semanas y días a partir de la FUR, y Fecha Probable de Parto (FPP) mediante la Regla de Naegele.
- **Ginecología Oncológica y Ecográfica:**
  - Clasificación **O-RADS (1 a 5)** para riesgo de malignidad en masas anexiales.
  - Estadificación endometrial **FIGO** para planificación terapéutica.
- **Reportes Clínicos Oficiales:** Generación de PDF tipográfico con formato de alta calidad médica (`/api/v1/reportes/ginecologia/{id}`) con autenticación por query token y firma digital.

### Módulo 5: PACS / DICOM & OHIF Viewer

- **Orthanc 24.4:** Configurado con motor PostgreSQL dedicado (`orthanc_db`), autenticación por roles, puerto DICOM 4242 para conectividad con equipos de imagen y endpoints DICOMweb/WADO.
- **OHIF Viewer v3.8:** Integrado en iframe sin recargas de página, con herramientas de ajuste de ventana (WW/WL), medición milimétrica, zoom, paneo y comparativa de series temporales.

### Módulo 6: Subsistema de Adjuntos Clínicos

- **Formatos Permitidos:** PDF, JPEG, PNG, DICOM.
- **Almacenamiento:** En base de datos PostgreSQL (`LargeBinary`), cuota máxima por consulta y soft-delete.
- **Visualización Segura:** Dependencia `get_current_user_from_request` en backend para permitir autenticación vía Query Param `?token=` en etiquetas `<img>` e `<iframe/embed>`.
- **UI:** Dropzone con arrastrar y soltar, previsualizador modal interactivo y descarga directa.

### Módulo 7: Subsistema de Voz & Transcripción ASR (Whisper Local)

- **Contenedor:** `onerahmet/openai-whisper-asr-webservice:latest` corriendo en la red interna `hce_back`.
- **Privacidad HIPAA:** El procesamiento de voz es 100% local, no requiere internet ni envía audio a OpenAI/Google.
- **Frontend:** Grabación desde el navegador (`audio/webm`), visualizador de grabación activo y transcripción con botón de inserción directa en notas de consulta.

### Módulo 8: Generación de Reportes PDF

- **Tecnología:** Backend con plantillas HTML tipográficas oficiales y estilos CSS estructurados para historia clínica legal.
- **Autenticación en Descarga:** Función `obtenerReporteUrl()` inyecta token JWT en la URL para descarga instantánea o apertura en nueva pestaña desde el botón del informe.

### Módulo 9: Seguridad, Control de Acceso y Auditoría

- **Seguridad en Reposo:** Cifrado simétrico AES-256 (Fernet) para datos sensibles de identificación.
- **Protección contra Fuerza Bruta:** Bloqueo automático de 30 minutos tras 5 intentos fallidos de inicio de sesión.
- **Auditoría Forense Inmutable:** Cada creación, consulta, descarga de adjunto o modificación se almacena en `audit_logs` con IP, ID de usuario y marca temporal.
- **Segmentación de Red:** Nginx aísla los servicios internos; la base de datos y Whisper no tienen puertos expuestos al exterior.

---

## 🎯 4. Nivel Alcanzado y Brechas para la Meta Total (100%)

### Estado de Sub-Fases:

- [x] **Fase 1:** Backend Core + BD + Auth (100%)
- [x] **Fase 2:** PACS: Orthanc + OHIF Viewer (95%)
- [x] **Fase 3:** Frontend: UI + Mastograma SVG (95%)
- [x] **Fase 4.1:** Backend Ginecología y Obstetricia (100%)
- [x] **Fase 4.2:** Backend Subsistema de Adjuntos (100%)
- [x] **Fase 4.3:** Backend Subsistema de Voz (100%)
- [x] **Fase 4.4:** Frontend Ginecología y Obstetricia (100%)
- [x] **Fase 4.5:** Frontend Subsistema de Adjuntos (100%)
- [x] **Fase 4.6:** Frontend Subsistema de Voz (100%)
- [x] **Fase 4.7:** Validación y Documentación (100%)
- [x] **Fase 4.8:** Estabilización End-to-End (Smoke test, buscador, firma, adjuntos) (100%)
- [x] **Fase 4.15:** Nuevos campos clínicos de Mastología (100%)
- [x] **Fase 4.16:** Integración Whisper ASR en Formularios Clínicos (DictableField en Mastología, Cirugía y Ginecología) (100%)
- [x] **Fase 4.17:** Antecedentes Gineco-Obstétricos, v-NOTES (SEGO 2026), riesgo adherencial, interoperabilidad HL7/FHIR y Reporte PDF (100%)
- [x] **Fase 4.18:** Rediseño Vectorial Anatómico del Examen Pélvico Interactivo (100%)
- [x] **Fase 4.19:** Mastograma Interactivo y Estudios Complementarios en Ginecología y Obstetricia (100%)

### Brechas Pendientes para el 100% (Sub-fases 4.10 a 4.14):

|  Código  | Tarea Pendiente                                                                                                                                                       | Prioridad | Plan de Implementación                                                              |
| :------: | :-------------------------------------------------------------------------------------------------------------------------------------------------------------------- | :-------: | :---------------------------------------------------------------------------------- |
| **4.10** | **Testing Automatizado:** Cobertura de tests unitarios y de integración con `pytest` para routers de adjuntos, voz y ginecología, más pruebas E2E en frontend.        |  🔴 Alta  | Configurar runner `pytest` y fixtures con base de datos en memoria/test.            |
| **4.11** | **Verificación Automatizada de Backups:** Drill script que no solo haga dump, sino que verifique la restauración periódica en contenedor de prueba.                   | 🟡 Media  | Extender `backup.sh` con script de comprobación mensual de consistencia.            |
| **4.12** | **Monitoreo & Telemetría:** Monitoreo del almacenamiento de Orthanc y Postgres con alertas tempranas de saturación de disco.                                          | 🟡 Media  | Implementar endpoint `/metrics` en backend y script de alerta de espacio en disco.  |
| **4.13** | **Módulo de Estadísticas y Epidemiología:** Vista analítica agregada para directores médicos (casos por estadio TNM, distribución BI-RADS).                           |  🟢 Baja  | Router de estadísticas con agregaciones SQL optimizadas y gráficos en frontend.     |
| **4.14** | **IA Médica Generativa (Extracción Semántica):** Pasar del stub en `voice_service.py` a extracción estructurada mediante SLM/LLM local (MedLlama/Mistral vía Ollama). |  🟢 Baja  | Integrar API Ollama local para autocompletar campos estructurados desde el dictado. |

---

## 💡 5. Recomendaciones Estratégicas de Ingeniería

### Funcionamiento & Rendimiento:

1. **Migración de Adjuntos a MinIO/S3 (a largo plazo):** Para clínicas con más de 10,000 consultas, transferir los binarios desde la tabla `adjuntos_consulta` a un almacenamiento de objetos S3/MinIO on-premise, conservando solo los metadatos y hashes en PostgreSQL.
2. **Virtualización de Listas:** Aplicar virtualización (`react-window`) en `PacientesPage.tsx` para mantener 60 FPS fijos incluso con catálogos extensos.

### Niveles y Control de Acceso:

1. **Rol de Enfermería y Triage:** Incorporar el rol `ENFERMERIA` con acceso acotado al registro de constantes vitales y antecedentes, protegiendo diagnósticos oncológicos confidenciales.
2. **Doble Factor de Autenticación (2FA / TOTP):** Activar 2FA obligatorio para cuentas con privilegios de firma médica o administración de sistema.

### Seguridad Clínica:

1. **Rotación Criptográfica de Llaves Fernet:** Añadir soporte de `MultiFernet` para rotar `ENCRYPTION_KEY` periódicamente sin tiempo de inactividad.
2. **Compresión DICOM sin pérdidas:** Habilitar compresión JPEG-LS en Orthanc para reducir hasta un 65% el volumen de almacenamiento de imágenes radiológicas.

---

## 🕸️ 6. Métricas del Grafo de Conocimiento (Graphify)

_Resultados de la indexación del corpus completo efectuada el 2026-11-08:_

- **Archivos Indexados:** 868 archivos (~1,376,085 palabras).
- **Topología del Grafo:** **13,306 nodos**, **22,268 aristas** y **1,094 comunidades**.
- **Fidelidad de Extracción:** 87% EXTRACTADA · 13% INFERIDA (confianza promedio: 0.78).
- **Archivos de Conocimiento Generados:**
  - `graphify-out/graph.json` (Grafo completo para consultas semánticas y caminos).
  - `graphify-out/GRAPH_REPORT.md` (Reporte de comunidades, hubs y relaciones).

---

_Este informe debe actualizarse cada vez que se agregue una migración, se cierre una sub-fase o se modifiquen contratos de API._
