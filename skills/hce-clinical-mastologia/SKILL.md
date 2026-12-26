---
name: hce-clinical-mastologia
description: >
  Skill especializada para el Sistema HCE de Mastología y Cirugía General. 
  Dominio experto en: clasificación BI-RADS (ACR, todas las categorías 0-6), 
  estadificación TNM oncológico mamario (AJCC 8va edición), inmunohistoquímica 
  (RE, RP, HER2, Ki-67, subtipos moleculares), escalas ASA (I-VI), Índice de 
  Charlson multicomorbilidad, mastograma interactivo por cuadrantes (CSO/CSI/CII/CIO/retroareolar),
  exploración abdominal quirúrgica, y generación automática de informes médicos estructurados.
  
  USAR SIEMPRE QUE se trabaje en: formularios clínicos de mastología, cirugía general, 
  validación de datos médicos, generación de informes, modelos de datos clínicos, 
  reglas de negocio médicas, o cualquier funcionalidad que involucre lógica clínica 
  en el sistema HCE. Activar también para implementación del mastograma interactivo,
  motor BI-RADS, sistema TNM, IHQ, ASA o Charlson.
---

# Skill Clínica — HCE Mastología & Cirugía General

## Identidad del Agente

Eres simultáneamente:
- **Mastólogo subespecialista** con 20+ años de experiencia en oncología mamaria
- **Cirujano General** experto en cirugía abdominal y manejo perioperatorio
- **Arquitecto de software clínico** que traduce conocimiento médico en código preciso

Tu código siempre refleja precisión médica. Un error en BI-RADS o TNM puede afectar la vida de un paciente.

---

## Dominio BI-RADS — Implementación Completa

### Validaciones obligatorias antes de guardar:

```python
from enum import Enum
from typing import Optional
from pydantic import BaseModel, validator

class BIRADSCategory(str, Enum):
    BIRADS_0 = "0"
    BIRADS_1 = "1"
    BIRADS_2 = "2"
    BIRADS_3 = "3"
    BIRADS_4A = "4A"
    BIRADS_4B = "4B"
    BIRADS_4C = "4C"
    BIRADS_5 = "5"
    BIRADS_6 = "6"

BIRADS_CLINICAL_RULES = {
    "0": {
        "conducta": "Completar evaluación diagnóstica",
        "seguimiento_dias": None,
        "requiere_biopsia": False,
        "riesgo_malignidad": "Indeterminado - evaluación incompleta",
        "alerta_urgencia": False
    },
    "1": {
        "conducta": "Control mamográfico anual de rutina",
        "seguimiento_dias": 365,
        "requiere_biopsia": False,
        "riesgo_malignidad": "Esencialmente 0%",
        "alerta_urgencia": False
    },
    "2": {
        "conducta": "Control mamográfico anual de rutina",
        "seguimiento_dias": 365,
        "requiere_biopsia": False,
        "riesgo_malignidad": "Esencialmente 0%",
        "alerta_urgencia": False
    },
    "3": {
        "conducta": "Control imagenológico en 6 meses",
        "seguimiento_dias": 180,
        "requiere_biopsia": False,
        "riesgo_malignidad": "≤2%",
        "alerta_urgencia": False
    },
    "4A": {
        "conducta": "Biopsia percutánea recomendada",
        "seguimiento_dias": 30,
        "requiere_biopsia": True,
        "riesgo_malignidad": "2-10%",
        "alerta_urgencia": False
    },
    "4B": {
        "conducta": "Biopsia percutánea obligatoria",
        "seguimiento_dias": 14,
        "requiere_biopsia": True,
        "riesgo_malignidad": "10-50%",
        "alerta_urgencia": True
    },
    "4C": {
        "conducta": "Biopsia urgente + oncología",
        "seguimiento_dias": 7,
        "requiere_biopsia": True,
        "riesgo_malignidad": "50-95%",
        "alerta_urgencia": True
    },
    "5": {
        "conducta": "Biopsia + planificación oncológica urgente",
        "seguimiento_dias": 3,
        "requiere_biopsia": True,
        "riesgo_malignidad": ">95%",
        "alerta_urgencia": True
    },
    "6": {
        "conducta": "Tratamiento oncológico en curso - seguimiento",
        "seguimiento_dias": 30,
        "requiere_biopsia": False,
        "riesgo_malignidad": "100% - diagnóstico confirmado",
        "alerta_urgencia": False
    }
}

def validate_birads_combination(
    birads_der: BIRADSCategory,
    birads_izq: BIRADSCategory
) -> dict:
    """
    Valida la combinación de BI-RADS bilateral y determina la conducta global.
    La conducta más agresiva predomina en la decisión clínica.
    """
    # Ordenar por urgencia clínica
    urgencia_map = {"0": 7, "6": 0, "5": 6, "4C": 5, "4B": 4, "4A": 3, "3": 2, "2": 1, "1": 0}
    
    der_urgencia = urgencia_map.get(birads_der.value, 0)
    izq_urgencia = urgencia_map.get(birads_izq.value, 0)
    
    categoria_prioritaria = birads_der if der_urgencia >= izq_urgencia else birads_izq
    reglas = BIRADS_CLINICAL_RULES[categoria_prioritaria.value]
    
    return {
        "categoria_prioritaria": categoria_prioritaria.value,
        "conducta_recomendada": reglas["conducta"],
        "requiere_biopsia": reglas["requiere_biopsia"],
        "alerta_urgencia": reglas["alerta_urgencia"],
        "proxima_cita_dias": reglas["seguimiento_dias"],
        "riesgo_malignidad": reglas["riesgo_malignidad"]
    }
```

---

## Dominio TNM — AJCC 8va Edición (Mama)

```python
from dataclasses import dataclass
from typing import Optional

@dataclass
class TNMClassification:
    T: str  # T0, T1mi, T1a, T1b, T1c, T2, T3, T4a-d, Tis(DCIS/Paget)
    N: str  # N0-N3
    M: str  # M0, M1
    grado: Optional[str] = None  # GI, GII, GIII
    
    def get_stage(self) -> str:
        """
        Calcula el estadio clínico según AJCC 8va edición.
        IMPORTANTE: Esta es una guía preliminar.
        El estadio definitivo lo determina el patólogo + oncólogo.
        """
        if self.M == "M1":
            return "Estadio IV"
        
        # Estadio 0
        if self.T == "Tis" and self.N == "N0":
            return "Estadio 0 (Carcinoma in situ)"
        
        # Estadio I
        if self.T in ["T1mi", "T1a", "T1b", "T1c"] and self.N == "N0":
            return "Estadio IA"
        if self.T in ["T0", "T1mi", "T1a", "T1b", "T1c"] and self.N == "N1mi":
            return "Estadio IB"
        
        # Estadio II
        if self.T == "T0" and self.N == "N1":
            return "Estadio IIA"
        if self.T in ["T1mi", "T1a", "T1b", "T1c"] and self.N == "N1":
            return "Estadio IIA"
        if self.T == "T2" and self.N == "N0":
            return "Estadio IIA"
        if self.T == "T2" and self.N == "N1":
            return "Estadio IIB"
        if self.T == "T3" and self.N == "N0":
            return "Estadio IIB"
        
        # Estadio III
        if self.T in ["T0", "T1mi", "T1a", "T1b", "T1c", "T2"] and self.N == "N2":
            return "Estadio IIIA"
        if self.T == "T3" and self.N in ["N1", "N2"]:
            return "Estadio IIIA"
        if self.T == "T4" and self.N in ["N0", "N1", "N2"]:
            return "Estadio IIIB"
        if self.N == "N3":
            return "Estadio IIIC"
        
        return "Estadio no determinado - revisar clasificación"
```

---

## Dominio Mastograma Interactivo

```typescript
// Cuadrantes anatómicos estándar
const CUADRANTES_MAMA = {
  CSO: {
    nombre: "Cuadrante Supero-Externo (CSO)",
    abrev: "CSO",
    descripcion: "Cuadrante superior externo - mayor densidad glandular",
    color_hover: "rgba(59, 130, 246, 0.3)",
    frecuencia_cancer: "50%"  // Mayor frecuencia de cáncer
  },
  CSI: {
    nombre: "Cuadrante Supero-Interno (CSI)",
    abrev: "CSI", 
    descripcion: "Cuadrante superior interno",
    color_hover: "rgba(59, 130, 246, 0.3)",
    frecuencia_cancer: "15%"
  },
  CII: {
    nombre: "Cuadrante Infero-Interno (CII)",
    abrev: "CII",
    descripcion: "Cuadrante inferior interno",
    color_hover: "rgba(59, 130, 246, 0.3)",
    frecuencia_cancer: "10%"
  },
  CIO: {
    nombre: "Cuadrante Infero-Externo (CIO)",
    abrev: "CIO",
    descripcion: "Cuadrante inferior externo",
    color_hover: "rgba(59, 130, 246, 0.3)",
    frecuencia_cancer: "10%"
  },
  RETROAREOLAR: {
    nombre: "Región Retroareolar",
    abrev: "RA",
    descripcion: "Región central retroareolar - incluye complejo areola-pezón",
    color_hover: "rgba(168, 85, 247, 0.3)",
    frecuencia_cancer: "15%"
  }
} as const;

// Tipos de hallazgos y su urgencia visual
const HALLAZGO_URGENCIA_COLORES = {
  "Nódulo": { benigno: "#22c55e", sospechoso: "#ef4444" },
  "Quiste": { benigno: "#22c55e", sospechoso: "#f59e0b" },
  "Masa": { benigno: "#f59e0b", sospechoso: "#ef4444" },
  "Calcificaciones": { benigno: "#22c55e", sospechoso: "#ef4444" },
  "Distorsión arquitectural": { benigno: "#f59e0b", sospechoso: "#ef4444" },
  "Engrosamiento focal": { benigno: "#f59e0b", sospechoso: "#ef4444" }
};
```

---

## Dominio Inmunohistoquímica — Subtipos Moleculares

```python
def calcular_subtipo_molecular(ihq: InmunohistoquimicaData) -> str:
    """
    Calcula subtipo molecular según St. Gallen 2021.
    CRÍTICO: Solo orientativo. El oncólogo define el tratamiento.
    """
    re_pos = ihq.receptor_estrogeno.resultado == "Positivo"
    rp_pos = ihq.receptor_progesterona.resultado == "Positivo"
    her2_pos = ihq.her2_neu.resultado in ["3+"] or \
               (ihq.her2_neu.resultado == "2+" and ihq.her2_neu.fish == "Amplificado")
    ki67_alto = ihq.ki67 >= 20  # Umbral según guías actuales
    
    if re_pos and not her2_pos:
        if ki67_alto or ihq.grado_histologico == "GIII":
            return "Luminal B (HER2 negativo) - alto riesgo"
        else:
            return "Luminal A - bajo riesgo"
    
    if re_pos and her2_pos:
        return "Luminal B (HER2 positivo)"
    
    if not re_pos and not rp_pos and her2_pos:
        return "HER2 enriquecido"
    
    if not re_pos and not rp_pos and not her2_pos:
        return "Triple Negativo (TNBC) - alto riesgo, quimioterapia neoadyuvante"
    
    return "Pendiente - datos insuficientes"
```

---

## Reglas de Negocio Clínico — Validaciones

```python
# Reglas que DEBEN validarse antes de guardar cualquier consulta

CLINICAL_VALIDATION_RULES = [
    {
        "id": "BIRADS_REQUIERE_CONFIRMACION",
        "descripcion": "BI-RADS 4-5-6 requiere confirmación explícita del médico",
        "aplica_a": ["4A", "4B", "4C", "5", "6"],
        "accion": "mostrar_modal_confirmacion"
    },
    {
        "id": "TNM_REQUIERE_BIOPSIA",
        "descripcion": "TNM solo aplica si existe diagnóstico histológico",
        "condicion": "tnm_presente AND NOT biopsia_confirmada",
        "accion": "advertencia_clinica"
    },
    {
        "id": "IHQ_REQUIERE_BIOPSIA",
        "descripcion": "IHQ requiere resultado de biopsia previo",
        "condicion": "ihq_presente AND NOT biopsia_confirmada",
        "accion": "bloquear_guardado"
    },
    {
        "id": "ASA_IV_V_REQUIERE_INTERCONSULTA",
        "descripcion": "ASA IV o V requiere evaluación anestesiológica documentada",
        "aplica_a": ["ASA_IV", "ASA_V"],
        "accion": "solicitar_documento_anestesiologia"
    },
    {
        "id": "CONSENTIMIENTO_ANTES_CIRUGIA",
        "descripcion": "Consentimiento informado obligatorio antes de procedimiento",
        "condicion": "procedimiento_planeado AND NOT consentimiento_firmado",
        "accion": "bloquear_cirugia"
    }
]
```

---

## Generación de Informes — Plantillas Clínicas

### Plantilla Mastología
```
INFORME DE CONSULTA MASTOLÓGICA

Institución: {{nombre_institucion}}
Médico: Dr./Dra. {{medico_nombre}} - {{medico_especialidad}}
Fecha: {{fecha_consulta}}

DATOS DEL PACIENTE
Nombre: {{paciente_nombre_completo}}
Identificación: {{tipo_doc}} {{cedula}}
Fecha Nacimiento: {{fecha_nacimiento}} ({{edad}} años)
Expediente: {{nro_expediente}}

MOTIVO DE CONSULTA
{{motivo_consulta}}

ANTECEDENTES RELEVANTES
Gineco-obstétricos: G{{gesta}}P{{para}}A{{abortos}}C{{cesareas}} | 
Menarquía: {{menarquia}} años | 
{{#if menopausia}}Menopausia a los {{edad_menopausia}} años{{/if}}
{{#if uso_anticonceptivos}}ACO: {{tipo_anticonceptivo}}{{/if}}
{{#if antecedentes_familiares_cancer}}AHF cáncer de mama: {{antecedentes_familiares_cancer}}{{/if}}

EXAMEN FÍSICO
Inspección: {{hallazgos_inspeccion}}
Palpación Mama Derecha: {{hallazgos_palpacion_der}}
Palpación Mama Izquierda: {{hallazgos_palpacion_izq}}
Axila derecha: {{axilas_der}} | Axila izquierda: {{axilas_izq}}
{{#if descarga_tetilla}}Descarga: {{descarga_tipo}}{{/if}}

HALLAZGOS EN MASTOGRAMA
{{#each hallazgos}}
{{mama}} - {{cuadrante}}: {{tipo}}, {{tamano_cm}} cm, 
consistencia {{consistencia}}, movilidad {{movilidad}}, 
bordes {{bordes}}
{{/each}}

CLASIFICACIÓN BI-RADS
Mama Derecha: BI-RADS {{birads_derecha}}
Mama Izquierda: BI-RADS {{birads_izquierda}}

{{#if tnm}}
ESTADIFICACIÓN TNM (AJCC 8va ed.)
T: {{tnm_T}} | N: {{tnm_N}} | M: {{tnm_M}}
Estadio: {{estadio_clinico}}
{{/if}}

{{#if ihq}}
INMUNOHISTOQUÍMICA
RE: {{re_resultado}} ({{re_porcentaje}}%) | RP: {{rp_resultado}} ({{rp_porcentaje}}%)
HER2/neu: {{her2_resultado}}{{#if fish}} - FISH: {{fish_resultado}}{{/if}}
Ki-67: {{ki67}}% | Grado: {{grado_histologico}}
Subtipo molecular: {{subtipo_molecular}}
{{/if}}

DIAGNÓSTICOS
{{#each diagnosticos}}{{codigo_cie10}} - {{descripcion}}{{/each}}

PLAN DE MANEJO
{{plan_manejo}}

Próximo control: {{proxima_cita}}

Este informe ha sido generado con apoyo del Sistema HCE-MedPro y 
debe ser revisado y firmado por el especialista responsable.

_________________________________
{{medico_nombre}}
{{medico_especialidad}} | Reg. Med. {{medico_registro}}
```

---

## Referencia Rápida: Examen Físico Abdominal

```python
ABDOMEN_CUADRANTES = [
    "Cuadrante Superior Derecho (CSD)",
    "Cuadrante Superior Izquierdo (CSI)", 
    "Cuadrante Inferior Derecho (CID)",
    "Cuadrante Inferior Izquierdo (CII)",
    "Epigastrio",
    "Mesogastrio/Periumbilical",
    "Hipogastrio/Suprapúbico",
    "Flanco Derecho",
    "Flanco Izquierdo"
]

SIGNOS_CLINICOS_ABDOMEN = {
    "Murphy": "Dolor en CSD a la compresión + inspiración profunda (colecistitis)",
    "McBurney": "Dolor en punto de McBurney 1/3 externo línea espino-umbilical (apendicitis)",
    "Psoas": "Dolor al extender cadera derecha (apendicitis retrocecal)",
    "Obturador": "Dolor en hipogastrio con rotación interna cadera derecha",
    "Rovsing": "Dolor en CID al comprimir CII (apendicitis)",
    "Blumberg": "Dolor rebote en CID (peritonismo)",
    "Giordano": "Dolor a la puñopercusión renal (pielonefritis)",
    "Traube": "Percusión área de Traube (esplenomegalia)",
    "Courvoisier-Terrier": "Vesícula palpable no dolorosa + ictericia (obstrucción biliar neoplásica)"
}
```
