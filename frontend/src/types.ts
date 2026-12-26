// frontend/src/types.ts

export type Sexo = 'F' | 'M' | 'Otro';
export type TipoDocumento = 'CC' | 'CE' | 'PA' | 'RC' | 'TI';
export type Regimen = 'Contributivo' | 'Subsidiado' | 'Particular' | 'Otro';
export type GrupoSanguineo = 'A+' | 'A-' | 'B+' | 'B-' | 'AB+' | 'AB-' | 'O+' | 'O-';
export type Rol = 'ARQUITECTO_SISTEMA' | 'MEDICO_MASTOLOGIA' | 'MEDICO_CIRUGIA' | 'MEDICO_GINECO_OBSTETRICIA' | 'ENFERMERIA' | 'LECTURA';

export interface Usuario {
  id: string;
  nombre: string;
  apellido: string;
  cedula: string;
  correo: string;
  rol: Rol;
  token?: string;
}

export interface Paciente {
  id_paciente: string;
  nro_expediente: string;
  cedula_identidad: string;
  tipo_documento: TipoDocumento;
  nombres: string;
  apellidos: string;
  fecha_nacimiento: string;
  sexo: Sexo;
  direccion: string;
  estado_civil?: string;
  telefono: string;
  telefono_alt?: string;
  correo?: string;
  ocupacion?: string;
  grupo_sanguineo?: GrupoSanguineo;
  eps?: string;
  regimen: Regimen;
  fecha_registro: string;
  activo: boolean;
  observaciones_generales?: string;
}

export type Especialidad = 'Mastologia' | 'Cirugia General' | 'Ginecologia y Obstetricia';
export type TipoConsulta = 'Primera Vez' | 'Control' | 'Urgencia' | 'Seguimiento' | 'Preoperatorio' | 'Postoperatorio' | 'Control Prenatal' | 'Control Postparto' | 'Citologia';

export interface ConsultaBase {
  id_consulta: string;
  id_paciente: string;
  medico_id: string;
  fecha_consulta: string;
  especialidad: Especialidad;
  tipo_consulta: TipoConsulta;
  motivo_consulta: string;
  historia_clinica: string;
  activa: boolean;
  informe_generado?: string;
  informe_firmado: boolean;
  medico_nombre?: string;
}

// === TIPOS DE MASTOLOGÍA ===
export interface CuadranteData {
  tiene_hallazgo: boolean;
  hallazgos: Hallazgo[];
  coordenadas_svg?: { x: number; y: number }[];
}

export interface Hallazgo {
  id: string;
  tipo: 'Nodulo' | 'Quiste' | 'Masa' | 'Calcificaciones' | 'Distorsion arquitectural' | 'Engrosamiento focal';
  tamano_cm: number;
  dolor: 'Ausente' | 'Leve' | 'Moderado' | 'Intenso';
  consistencia: 'Blanda' | 'Elastica' | 'Dura' | 'Petrea';
  movilidad: 'Movil' | 'Parcialmente movil' | 'Fija';
  fijacion: 'Libre' | 'Fija a piel' | 'Fija a plano profundo' | 'Multifijada';
  bordes: 'Regulares' | 'Irregulares' | 'Espiculados' | 'Microlobulados';
  estudio_dicom_uid?: string;
  notas?: string;
}

export interface MamaData {
  cuadrantes: {
    CSE: CuadranteData | null;
    CSI: CuadranteData | null;
    CII: CuadranteData | null;
    CIE: CuadranteData | null;
    retroareolar: CuadranteData | null;
  };
  piel: 'Normal' | 'Retraccion' | 'Edema' | 'Ulceracion' | 'Eritema';
  pezon: 'Normal' | 'Retraccion' | 'Inversion' | 'Descarga';
  tipo_descarga?: 'Serosa' | 'Sanguinolenta' | 'Lechosa' | 'Purulenta';
  simetria: 'Simetrica' | 'Asimetrica';
  observacion_adicional?: string;
}

export interface MastogramaData {
  mama_derecha: MamaData;
  mama_izquierda: MamaData;
  fecha_registro: string;
  observacion_global?: string;
}

export interface IHQData {
  receptor_estrogeno: {
    resultado: 'Positivo' | 'Negativo';
    porcentaje?: number;
    intensidad?: 'Debil' | 'Moderado' | 'Fuerte';
  };
  receptor_progesterona: {
    resultado: 'Positivo' | 'Negativo';
    porcentaje?: number;
    intensidad?: 'Debil' | 'Moderado' | 'Fuerte';
  };
  her2_neu: {
    resultado: '0' | '1+' | '2+' | '3+';
    fish?: 'Amplificado' | 'No amplificado' | 'Pendiente';
  };
  ki67: number;
  grado_histologico: 'GI' | 'GII' | 'GIII';
  subtipo_molecular_calculado: 'Luminal A' | 'Luminal B HER2-' | 'Luminal B HER2+' | 'HER2 enriquecido' | 'Triple Negativo' | 'Pendiente';
}

export interface DiagnosticoCIE10 {
  codigo: string;
  descripcion: string;
}

export interface EstudioSolicitado {
  tipo: string;
  indicacion?: string;
}

export interface ResultadoLaboratorio {
  analisis: string;
  resultado: string;
  fecha?: string;
}

export interface Medicamento {
  nombre: string;
  dosis: string;
  frecuencia: string;
  duracion: string;
}

export interface ConsultaMastologia {
  id_consulta: string;
  enfermedad_actual?: string;
  menarquia?: number;
  ciclos_menstruales?: string;
  gesta?: number;
  para?: number;
  abortos?: number;
  cesareas?: number;
  fum?: string;
  menopausia?: boolean;
  edad_menopausia?: number;
  lactancia_materna?: boolean;
  meses_lactancia?: number;
  uso_anticonceptivos?: boolean;
  tipo_anticonceptivo?: string;
  terapia_hormonal?: boolean;
  cancer_mama_familiar?: boolean;
  parentesco_edad_cancer_mama?: string;
  cancer_ovario_pancreas_prostata_familiar?: boolean;
  
  inspeccion_estatica?: string;
  inspeccion_dinamica?: string;
  
  mastograma: MastogramaData;
  eco_mamario?: string;
  mamografia?: string;
  birads_derecha?: string;
  birads_izquierda?: string;
  justificacion_birads?: string;
  nota_adicional_birads?: string;
  tnm_t?: string;
  tnm_n?: string;
  tnm_m?: string;
  estadio_clinico?: string;
  inmunohistoquimica?: IHQData;
  
  plan_manejo?: string;
  estudios_solicitados?: EstudioSolicitado[];
  resultados_laboratorio?: ResultadoLaboratorio[];
  medicamentos?: Medicamento[];
  proxima_cita_dias?: number;
  estudios_dicom_ids?: string[];
}

// === TIPOS DE CIRUGÍA GENERAL ===
export interface AntecedentesPatologicosCirugia {
  enfermedades: {
    hta: boolean;
    dm: boolean;
    cardiopatias: boolean;
    asma_epoc: boolean;
    enfermedad_renal: boolean;
    otras?: string;
  };
  cirugias_previas?: string;
  alergias: {
    medicamentosas?: string;
    otras?: string;
  };
  transfusionales: {
    realizadas: boolean | null;
    reacciones?: string;
  };
  medicacion_actual?: string;
}

export interface AntecedentesNoPatologicosCirugia {
  tabaco: {
    consume: boolean | null;
    frecuencia_anos?: string;
  };
  alcohol: {
    consume: boolean | null;
    frecuencia?: string;
  };
  drogas: {
    consume: boolean | null;
    especificar?: string;
  };
}

export interface AntecedentesFamiliaresCirugia {
  cardiovasculares_hta?: string;
  diabetes_endocrinopatias?: string;
  oncologicos?: string;
  otros?: string;
}

export interface AntecedentesCirugia {
  patologicos: AntecedentesPatologicosCirugia;
  no_patologicos: AntecedentesNoPatologicosCirugia;
  familiares: AntecedentesFamiliaresCirugia;
}

export interface EstudiosComplementariosCirugia {
  estudios_imagenologia?: string;
  hallazgos_imagen_directa?: string;
  pruebas_examenes_especiales?: string;
}

export interface ExamenAbdominal {
  inspeccion: string;
  ruidos_hidroaereos: 'Normales' | 'Aumentados' | 'Disminuidos' | 'Ausentes';
  palpacion_superficial: string;
  palpacion_profunda: string;
  dolor_localizado: boolean;
  cuadrantes_dolorosos: string[]; // Fosa iliaca derecha, etc.
  signos_peritoneales: {
    murphy: boolean;
    mcburney: boolean;
    blumberg: boolean;
    rovsing: boolean;
    psoas: boolean;
    obturador: boolean;
  };
  megalias: {
    hepatomegalia: boolean;
    esplenomegalia: boolean;
  };
  timpanismo: boolean;
  ascitis: boolean;
}

export interface ConsultaCirugiaGeneral {
  id_consulta: string;
  enfermedad_actual?: string;
  antecedentes?: AntecedentesCirugia;
  presion_arterial?: string;
  frecuencia_cardiaca?: number;
  frecuencia_respiratoria?: number;
  temperatura?: number;
  saturacion_o2?: number;
  peso_kg?: number;
  talla_cm?: number;
  imc_calculado?: number;
  
  antecedentes_quirurgicos?: string;
  medicamentos_actuales?: Medicamento[];
  alergias?: string;
  
  escala_asa?: 'ASA I' | 'ASA II' | 'ASA III' | 'ASA IV' | 'ASA V' | 'ASA VI';
  justificacion_asa?: string;
  charlson_score?: number;
  charlson_comorbilidades?: string[];
  charlson_mortalidad_10a?: string;
  
  examen_abdominal?: ExamenAbdominal;
  estudios_complementarios?: EstudiosComplementariosCirugia;
  
  procedimiento_planeado?: string;
  tecnica_anestesia?: 'General' | 'Regional' | 'Local' | 'Sedacion';
  tiempo_quirurgico_estimado_min?: number;
  consentimiento_informado: boolean;
  
  informe_operatorio?: string;
  evolucion_postoperatoria?: string;
  complicaciones?: string;
  estado_herida?: 'Limpia' | 'Infectada' | 'Dehiscente' | 'Cicatrizada';
  
  diagnosticos?: DiagnosticoCIE10[];
  resultados_laboratorio?: ResultadoLaboratorio[];
  plan_manejo?: string;
  medicamentos?: Medicamento[];
  proxima_cita_dias?: number;
  informacion_adicional?: string;
}

export interface EstudioDicom {
  orthanc_id: string;
  study_instance_uid: string;
  study_date: string;
  study_time: string;
  study_description: string;
  modalities: string;
  number_of_series: number;
  patient_id_dicom: string;
  patient_name: string;
  referring_physician: string;
  ohif_url?: string;
}

export interface AuditLog {
  id: string;
  usuario_id?: string;
  usuario_nombre?: string;
  accion: string;
  recurso: string;
  recurso_id?: string;
  timestamp: string;
  ip_address: string;
  exitoso: boolean;
  mensaje_error?: string;
}

// === TIPOS DE GINECOLOGÍA Y OBSTETRICIA ===
export interface ConsultaGinecologia {
  id_consulta: string;
  enfermedad_actual?: string;
  antecedentes_personales?: Record<string, unknown>;
  preferencia_abordaje_quirurgico?: string;
  hl7_fhir_compatible?: boolean;
  gesta?: number;
  para?: number;
  abortos?: number;
  cesareas?: number;
  hijos_vivos?: number;
  menarquia?: number;
  ciclos_menstruales?: string;
  fum?: string;
  metodo_anticonceptivo?: string;
  anticonceptivo_detalle?: string;
  vacunacion_vph?: boolean;
  dosis_vph?: number;
  citologia_vph_fecha?: string;
  citologia_vph_hallazgo?: string;
  salud_sexual?: Record<string, unknown>;
  pa_sistolica?: number;
  pa_diastolica?: number;
  frecuencia_cardiaca?: number;
  peso_kg?: number;
  talla_cm?: number;
  imc?: number;
  estado_general?: string;
  examen_mamario?: Record<string, unknown>;
  examen_pelvico?: Record<string, unknown>;
  ecografia?: Record<string, unknown>;
  orads_mr_score?: string;
  figo_invasion_miometrial?: string;
  figo_invasion_estromal_cervical?: boolean;
  compatible_dicom?: boolean;
  endometriosis?: Record<string, unknown>;
  diagnosticos?: DiagnosticoCIE10[];
  plan_manejo?: string;
  medicamentos?: Medicamento[];
  estudios_solicitados?: EstudioSolicitado[];
  prevencion?: Record<string, unknown>;
  proxima_cita_dias?: number;
  notas_dictado?: string;
  transcripcion_ia?: Record<string, unknown>;
}

// === TIPOS DE ADJUNTOS ===
export type CategoriaAdjunto = 'imagenologia' | 'fotografia_clinica' | 'colposcopia' | 'ecografia' | 'radiografia' | 'documento' | 'firma_consentimiento' | 'laboratorio' | 'otro';

export interface AdjuntoConsulta {
  id: string;
  id_consulta: string;
  nombre_original: string;
  mime_type: string;
  categoria: CategoriaAdjunto;
  descripcion?: string;
  metadatos_clinicos?: Record<string, unknown>;
  tamano_bytes: number;
  checksum_sha256: string;
  activo: boolean;
  creado_por?: string;
  created_at: string;
}

export interface AdjuntoUpdateRequest {
  descripcion?: string;
  categoria?: CategoriaAdjunto;
  metadatos_clinicos?: Record<string, unknown>;
}
