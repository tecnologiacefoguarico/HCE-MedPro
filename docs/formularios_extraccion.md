# Extracción de Formularios / Campos / Flujos — HCE-MedPro

## 1. PACIENTE (tabla `pacientes`)

| Campo | Tipo BD | Comportamiento |
|-------|---------|----------------|
| id | UUID PK | auto uuid4 |
| nro_expediente | String(20) unique not null idx | secuencial EXP-YYYY-NNNN |
| cedula_identidad | String(25) unique not null idx | regex letras/números/guiones/puntos; min4 max25; unicidad normalizada (sin puntos/guiones) → HTTP 409 con datos del existente |
| tipo_documento | Enum(CC,CE,PA,RC,TI) not null | dropdown |
| nombres | String(100) not null | min2 max100; regex letras/acentos; title() |
| apellidos | String(100) not null idx | idem; index trgm |
| fecha_nacimiento | Date not null | < hoy; edad ≤130; edad calculada (no almacenada) |
| sexo | Enum(F,M,Otro) not null | dropdown |
| estado_civil | String(30) | Soltero/a etc |
| grupo_sanguineo | String(5) | Literal A+/A-/.../O- |
| direccion | String(300) | |
| ocupacion | String(150) | |
| telefono | String(25) | min7 max25; dígitos+formato |
| telefono_alt | String(25) | max25 |
| correo | String(150) idx | EmailStr |
| eps | String(200) | |
| regimen | Enum(Contributivo,Subsidiado,Particular,Otro) not null default Particular | |
| activo | Boolean not null default true | |
| observaciones | Text | max2000 |
| created_at/updated_at | TimestampMixin | |

Flujo: POST /api/v1/pacientes/ (roles médico). Verificación reactiva de cédula (onBlur + debounce). Modal de alerta si existe. GET /verificar-cedula/{cedula}. Búsqueda q (debounce 250ms), limpiar X, spinner.

## 2. CONSULTA BASE (tabla `consultas`)

| Campo | Tipo BD | Comportamiento |
|-------|---------|----------------|
| id | UUID PK | |
| id_paciente | UUID FK pacientes RESTRICT idx | |
| id_medico | UUID FK usuarios RESTRICT | del JWT |
| fecha_consulta | DateTime(tz) not null | |
| especialidad | Enum(Mastología,Cirugía General,Ginecología y Obstetricia) not null | |
| tipo_consulta | Enum(Primera Vez,Control,Urgencia,Seguimiento,Preoperatorio,Postoperatorio) not null default Primera Vez | |
| motivo_consulta | Text not null | min10 max2000 |
| informe_generado | Text | |
| informe_firmado | Boolean default false | |
| activa | Boolean default true | |
| created_at/updated_at | | |

Flujo: seleccionar especialidad → crear consulta atómica (consulta + detalle especializado en 1 transacción) → firmar informe (FirmarInformeRequest: informe_final min50 + confirmacion=true irreversible) → GET detalle → reporte PDF.

## 3. MASTOLOGÍA (tabla `consultas_mastologia`)

Antecedentes gineco-obstétricos: menarquia int (8-20), gesta/para/abortos/cesareas int (0-20), menopausia bool, edad_menopausia int (35-70), lactancia bool, meses_lactancia int (0-120), uso_anticonceptivos bool, tipo_anticonceptivo String(200), terapia_hormonal bool.

Antecedentes oncológicos: cancer_mama_familiar bool, parentesco_edad_cancer_mama Text (max1000), cancer_ovario_pancreas_prostata_familiar bool.

enfermedad_actual Text (max5000).

mastograma_data JSONB (SVG 5 cuadrantes CSO/CSI/CII/CIO/Retroareolar + observación por mama).

eco_mamario Text (max5000), mamografia Text (max5000).

BI-RADS: birads_derecha/izquierda Enum(0,1,2,3,4A,4B,4C,5,6); justificacion_birads Text (max2000); nota_adicional_birads Text (max3000). 4A/4B/4C/5/6 requieren confirmación explícita; categoría más agresiva predomina bilateral.

TNM: tnm_t String(10), tnm_n String(10), tnm_m String(5), estadio_clinico String(50). Solo con biopsia confirmada (AJCC 8va).

inmunohistoquimica JSONB (RE, RP, HER2, Ki-67, grado histológico). Requiere biopsia previa; subtipo molecular Luminal A/B, HER2+, Triple Negativo.

plan_manejo Text (max3000), proxima_cita_dias int (1-730), notas_dictado Text (max2000), transcripcion_ia JSONB, medicamentos JSONB (lista {nombre,dosis,frecuencia,duracion,via}), estudios_solicitados JSONB (lista {tipo,descripcion,urgente}).

Flujo: Step1 motivo+enfermedad+antecedentes; Step2 mastograma+estudios complementarios+BI-RADS; Step3 TNM/IHQ+plan. DictableField (Whisper) en varios campos.

## 4. CIRUGÍA GENERAL (tabla `consultas_cirugia_general`)

Signos vitales: presion_arterial String(20) regex \d{2,3}/\d{2,3}; frecuencia_cardiaca int (30-250); frecuencia_respiratoria int (8-50); temperatura float (34-42); saturacion_o2 float (50-100); peso_kg float (2-500); talla_cm float (30-250); imc calculado.

ASA: asa Enum(ASA I..VI); justificacion_asa Text (max1000). ASA IV-V requiere evaluación anestesiológica documentada.

Charlson: charlson_score int (0-37); charlson_comorbilidades JSONB (lista strings); charlson_mortalidad_10a String(20).

enfermedad_actual Text (max5000); antecedentes JSONB (patológicos/no patológicos/familiares).

examen_abdominal JSONB; estudios_complementarios JSONB.

procedimiento_planeado Text (max500); consentimiento_firmado bool default false (obligatorio antes de cirugía); tecnica_anestesia String(50); tiempo_quirurgico_min int (5-720).

diagnosticos JSONB (lista {codigo,descripcion,principal}); plan_manejo Text (max3000); medicamentos JSONB; proxima_cita_dias int (1-730); informacion_adicional Text (max5000); notas_dictado Text (max2000); transcripcion_ia JSONB.

## 5. GINECOLOGÍA Y OBSTETRICIA (tabla `consultas_ginecologia_obstetricia`)

enfermedad_actual Text (max4000).

Antecedentes: antecedentes_personales JSONB (patologías crónicas, alergias, quirúrgicos, riesgo adherencial, procedimientos previos); preferencia_abordaje_quirurgico Enum(v-NOTES,Laparoscopia,Cirugía Robótica,Minilaparotomía); hl7_fhir_compatible bool default true.

Gineco-obstétricos: gesta/para/abortos/cesareas/hijos_vivos int (0-25); menarquia int (8-20); ciclos_menstruales String(200); fum Date; metodo_anticonceptivo Enum(Implante subdérmico,DIU,Otro); anticonceptivo_detalle Text (max1000); vacunacion_vph bool; dosis_vph int (0-3); citologia_vph_fecha Date; citologia_vph_hallazgo Text (max2000).

salud_sexual JSONB (sexología SEGO 2026).

Signos vitales: pa_sistolica int (60-250); pa_diastolica int (30-150); frecuencia_cardiaca int (30-220); peso_kg float (2-500); talla_cm float (30-250); estado_general String(200); imc calculado.

Examen físico: examen_mamario JSONB (mastograma por cuadrantes + observación); examen_pelvico JSONB (8 zonas anatómicas con hallazgos: severidad, tamaño mm, lateralidad, notas, dictado).

Estudios: ecografia JSONB; estudios_complementarios JSONB (6 modalidades: Ecografía, Doppler, RM, TC, Mamografía, HSG con hallazgos y fecha); orads_mr_score Enum(1-5); figo_invasion_miometrial Enum(<50,>50); figo_invasion_estromal_cervical bool; compatible_dicom bool default true; endometriosis JSONB (mapeo).

notas_dictado Text; transcripcion_ia JSONB.

Diagnóstico/plan: diagnosticos JSONB (lista {codigo,descripcion,principal}); plan_manejo Text (max4000); medicamentos JSONB; estudios_solicitados JSONB; prevencion JSONB; proxima_cita_dias int (1-730).

Flujo: Step1 motivo+enfermedad+antecedentes; Step2 gineco-obstétricos+sexología; Step3 signos+examen físico (pelvis diagrama interactivo + mastograma); Step4 estudios complementarios + diagnósticos + plan. DictableField en varios. PelvisDiagrama con zoom multi-región, presets, pines pulsantes.

## 6. ADJUNTOS (tabla `adjuntos_consulta`)

id UUID PK; id_consulta UUID FK consultas CASCADE idx; id_medico UUID FK usuarios RESTRICT.

nombre_original String(255); mime_type String(100); categoria Enum(imagenologia,fotografia_clinica,colposcopia,ecografia,radiografia,documento,firma_consentimiento,laboratorio,otro) not null; descripcion String(500).

archivo_bin LargeBinary (bytes); tamano_bytes BigInteger; checksum_sha256 String(64).

metadatos_clinicos JSONB (ej {cuadrante,lateralidad,fecha_estudio}); activo Boolean default true.

Flujo: subir (multipart) con validación mime/tamaño; listar; descargar/preview por id (JWT header o query ?token=); patch descripción/categoría; soft-delete (activo=false). Audit: ADJUNTO_CREADO/DESCARGADO/ELIMINADO.

## 7. USUARIO/AUTH (tabla `usuarios`)

Campos: correo, nombres, apellidos, cedula, registro_medico, password_hash (bcrypt), rol Enum(ARQUITECTO_SISTEMA, MEDICO_*, MEDICO_GINECO_OBSTETRICIA), activo. JWT 8h + refresh 30d rotación. 5 intentos fallidos = bloqueo 30min. Audit: LOGIN_OK, LOGIN_FALLIDO, CUENTA_BLOQUEADA, TOKEN_RENOVADO, USUARIO_MODIFICADO.

## 8. ESTUDIO DICOM (tabla `estudios_dicom`)

id UUID PK; id_consulta UUID FK consultas CASCADE idx; orthanc_study_id String(100) idx; study_instance_uid String(200); modalidad String(10) (MG,US,MR,CT,CR); descripcion_estudio String(300); fecha_estudio DateTime(tz); notas Text. Flujo: asociar estudio Orthanc a consulta; OHIF viewer iframe DICOMweb.

## 9. VOZ (transversal)

notas_dictado Text + transcripcion_ia JSONB en consultas mastología/cirugía/ginecología. Endpoint /voice/transcribir (multipart audio_file, Whisper) → texto; /voice/extraer (stub). DictableField: MediaRecorder audio/webm, Web Audio API barras de volumen, inserción append con puntuación. Contenedor whisper puerto 9000 red hce_back.

## 10. FLUJOS GENERALES

- Login → Dashboard → módulos (Pacientes, Mastología, Cirugía, Ginecología, PACS).
- Nuevo Paciente → verificar cédula → crear.
- Nueva consulta: SeleccionarEspecialidad → form especializado (steps) → guardar (PATCH) → firmar informe → detalle → reporte PDF.
- Adjuntos: upload/list/preview/download/delete por consulta.
- PACS: asociar estudio DICOM → viewer OHIF.
- Voz: dictado inline en campos textarea.
- Temas claro/oscuro; seguridad headers; audit log en acciones críticas.
- Migraciones Alembic 001-005.
- Reportes PDF descarga con token URL.

## 11. TABLAS AUXILIARES

refresh_tokens, audit_logs (acción, recurso, id_recurso, usuario, ip, timestamp), alembic_version.

## JSONB ESTRUCTURAS CLAVE

- mastograma_data: {mama_derecha:{cuadrantes:{CSO,CSI,CII,CIO,retroareolar:{hallazgos}}, piel, pezon, simetria, observacion}, mama_izquierda:{...}}
- inmunohistoquimica: {re,rp,her2,ki67,grado_histologico,subtipo_molecular}
- antecedentes (cirugía): {patologicos, no_patologicos, familiares}
- antecedentes_personales (gineco): {patologias_cronicas, alergias:{niega,descripcion}, quirurgicos, riesgo_adherencial, procedimientos_previos}
- salud_sexual: {...}
- examen_abdominal: {...}
- examen_pelvico: {hallazgos:[{zona,severidad,tamano_mm,lateralidad,notas}], total, fecha}
- examen_mamario (gineco): JSONB mastograma
- ecografia: {...}
- estudios_complementarios (gineco): {modalidades:[], hallazgos, fecha}
- endometriosis: {mapeo...}
- prevencion: {...}
- transcripcion_ia: {texto_estructurado, campos_extraidos, modo, timestamp, idioma}
- medicamentos: [{nombre,dosis,frecuencia,duracion,via}]
- estudios_solicitados: [{tipo,descripcion,urgente}]
- diagnosticos: [{codigo,descripcion,principal}]
- metadatos_clinicos (adjunto): {cuadrante,lateralidad,fecha_estudio}
- charlson_comorbilidades: [strings]
