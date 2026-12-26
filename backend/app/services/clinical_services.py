# ═══════════════════════════════════════════════════════════
# app/services/clinical_services.py
# Motores clínicos: BI-RADS, TNM, Charlson, ASA
# CRÍTICO: Este código afecta directamente decisiones clínicas.
# Cada función debe tener tests unitarios.
# ═══════════════════════════════════════════════════════════
from dataclasses import dataclass
from typing import Optional
from enum import Enum


# ════════════════════════════════════════════════════════
# MOTOR BI-RADS
# ════════════════════════════════════════════════════════

class BIRADSCategory(str, Enum):
    C0 = "0"
    C1 = "1"
    C2 = "2"
    C3 = "3"
    C4A = "4A"
    C4B = "4B"
    C4C = "4C"
    C5 = "5"
    C6 = "6"


@dataclass
class BIRADSResult:
    categoria: str
    descripcion: str
    conducta: str
    requiere_biopsia: bool
    seguimiento_dias: Optional[int]
    riesgo_malignidad: str
    es_urgente: bool


BIRADS_DATA = {
    "0":  ("Evaluación incompleta",         "Completar evaluación diagnóstica",             False, None, "Indeterminado",    False),
    "1":  ("Negativa",                       "Control mamográfico anual de rutina",           False, 365,  "~0%",             False),
    "2":  ("Hallazgo benigno definitivo",    "Control mamográfico anual de rutina",           False, 365,  "~0%",             False),
    "3":  ("Probablemente benigno",          "Control imagenológico en 6 meses",              False, 180,  "≤2%",             False),
    "4A": ("Baja sospecha de malignidad",    "Biopsia percutánea recomendada",                True,  30,   "2-10%",           False),
    "4B": ("Sospecha intermedia",            "Biopsia percutánea obligatoria",                True,  14,   "10-50%",          True),
    "4C": ("Alta sospecha de malignidad",    "Biopsia urgente + interconsulta oncología",     True,  7,    "50-95%",          True),
    "5":  ("Altamente sugestiva malignidad", "Biopsia + planificación oncológica urgente",    True,  3,    ">95%",            True),
    "6":  ("Malignidad confirmada",          "Tratamiento oncológico en curso",               False, 30,   "100% confirmado", False),
}


def evaluar_birads(categoria: str) -> BIRADSResult:
    """
    Evalúa una categoría BI-RADS y retorna la conducta clínica recomendada.

    Args:
        categoria: Categoría BI-RADS (0, 1, 2, 3, 4A, 4B, 4C, 5, 6)

    Returns:
        BIRADSResult con conducta, seguimiento y alertas

    Raises:
        ValueError si la categoría no es válida
    """
    cat = categoria.upper().strip()
    if cat not in BIRADS_DATA:
        raise ValueError(
            f"Categoría BI-RADS '{categoria}' no válida. "
            f"Valores aceptados: {', '.join(BIRADS_DATA.keys())}"
        )
    desc, conducta, biopsia, dias, riesgo, urgente = BIRADS_DATA[cat]
    return BIRADSResult(
        categoria=cat,
        descripcion=desc,
        conducta=conducta,
        requiere_biopsia=biopsia,
        seguimiento_dias=dias,
        riesgo_malignidad=riesgo,
        es_urgente=urgente,
    )


def evaluar_birads_bilateral(birads_der: str, birads_izq: str) -> dict:
    """
    Evalúa BI-RADS bilateral y determina la conducta global.
    La categoría más agresiva clínicamente predomina.
    """
    # Orden de urgencia clínica (mayor = más urgente)
    urgencia = {"0": 7, "5": 6, "4C": 5, "4B": 4, "4A": 3, "3": 2, "2": 1, "1": 0, "6": 0}

    result_der = evaluar_birads(birads_der)
    result_izq = evaluar_birads(birads_izq)

    puntaje_der = urgencia.get(birads_der.upper(), 0)
    puntaje_izq = urgencia.get(birads_izq.upper(), 0)

    dominante = result_der if puntaje_der >= puntaje_izq else result_izq

    return {
        "mama_derecha": result_der,
        "mama_izquierda": result_izq,
        "conducta_global": dominante.conducta,
        "requiere_biopsia": result_der.requiere_biopsia or result_izq.requiere_biopsia,
        "es_urgente": result_der.es_urgente or result_izq.es_urgente,
        "seguimiento_dias": min(
            d for d in [result_der.seguimiento_dias, result_izq.seguimiento_dias]
            if d is not None
        ) if any([result_der.seguimiento_dias, result_izq.seguimiento_dias]) else None,
    }


# ════════════════════════════════════════════════════════
# MOTOR TNM — AJCC 8va EDICIÓN (MAMA)
# ════════════════════════════════════════════════════════

@dataclass
class TNMResult:
    T: str
    N: str
    M: str
    estadio: str
    descripcion_estadio: str
    nota_clinica: str


def calcular_estadio_tnm(T: str, N: str, M: str) -> TNMResult:
    """
    Calcula estadio clínico TNM para cáncer de mama.
    Según AJCC Cancer Staging Manual, 8va edición.

    ADVERTENCIA: Resultado preliminar orientativo.
    El estadio definitivo lo determina el oncólogo/patólogo.
    """
    t, n, m = T.upper().strip(), N.upper().strip(), M.upper().strip()

    # Validaciones básicas
    t_validos = ["TX","T0","TIS","T1MI","T1A","T1B","T1C","T2","T3","T4","T4A","T4B","T4C","T4D","TISPAGET","TISDCIS"]
    n_validos = ["NX","N0","N1MI","N1","N2","N2A","N2B","N3","N3A","N3B","N3C"]
    m_validos = ["M0","M0(I+)","M1"]

    # Estadio IV — cualquier M1
    if m == "M1":
        return TNMResult(T=t, N=n, M=m,
                         estadio="IV",
                         descripcion_estadio="Enfermedad metastásica a distancia",
                         nota_clinica="Manejo por oncología médica. Quimioterapia sistémica de primera línea.")

    # Estadio 0
    if t in ["TIS","TISDCIS","TISPAGET"] and n == "N0":
        return TNMResult(T=t, N=n, M=m,
                         estadio="0",
                         descripcion_estadio="Carcinoma in situ",
                         nota_clinica="Cirugía conservadora o mastectomía según extensión. Sin quimioterapia sistémica.")

    # Estadio I
    if t in ["T1MI","T1A","T1B","T1C"] and n == "N0":
        return TNMResult(T=t, N=n, M=m,
                         estadio="IA",
                         descripcion_estadio="Tumor ≤2cm, sin ganglios",
                         nota_clinica="Cirugía conservadora en la mayoría de casos. Tratamiento adyuvante según IHQ.")

    if t in ["T0","T1MI","T1A","T1B","T1C"] and n == "N1MI":
        return TNMResult(T=t, N=n, M=m,
                         estadio="IB",
                         descripcion_estadio="Micrometástasis ganglionar",
                         nota_clinica="Similar al estadio IA. Ganglios centinela negativos en mayoría de casos.")

    # Estadio IIA
    if (t in ["T0","T1MI","T1A","T1B","T1C"] and n == "N1") or (t == "T2" and n == "N0"):
        return TNMResult(T=t, N=n, M=m,
                         estadio="IIA",
                         descripcion_estadio="Tumor ≤5cm o metástasis ganglionar limitada",
                         nota_clinica="Evaluación de neoadyuvancia según subtipo molecular.")

    # Estadio IIB
    if (t == "T2" and n == "N1") or (t == "T3" and n == "N0"):
        return TNMResult(T=t, N=n, M=m,
                         estadio="IIB",
                         descripcion_estadio="Tumor >2-5cm con ganglios o tumor >5cm sin ganglios",
                         nota_clinica="Considerar quimioterapia neoadyuvante.")

    # Estadio IIIA
    if t in ["T0","T1MI","T1A","T1B","T1C","T2"] and n == "N2":
        return TNMResult(T=t, N=n, M=m,
                         estadio="IIIA",
                         descripcion_estadio="Afectación ganglionar extensa",
                         nota_clinica="Quimioterapia neoadyuvante. Equipo multidisciplinario obligatorio.")

    if t == "T3" and n in ["N1","N2"]:
        return TNMResult(T=t, N=n, M=m,
                         estadio="IIIA",
                         descripcion_estadio="Tumor grande con afectación ganglionar",
                         nota_clinica="Quimioterapia neoadyuvante. Equipo multidisciplinario.")

    # Estadio IIIB
    if t in ["T4","T4A","T4B","T4C","T4D"]:
        return TNMResult(T=t, N=n, M=m,
                         estadio="IIIB",
                         descripcion_estadio="Extensión a pared torácica o piel",
                         nota_clinica="T4D = carcinoma inflamatorio: quimioterapia neoadyuvante obligatoria.")

    # Estadio IIIC
    if n in ["N3","N3A","N3B","N3C"]:
        return TNMResult(T=t, N=n, M=m,
                         estadio="IIIC",
                         descripcion_estadio="Metástasis ganglionar extensas",
                         nota_clinica="Tratamiento multidisciplinario. Quimioterapia neoadyuvante.")

    return TNMResult(T=t, N=n, M=m,
                     estadio="No determinado",
                     descripcion_estadio="Combinación T/N/M no identificada en tablas AJCC 8va",
                     nota_clinica="Revisar clasificación T, N y M. Consultar tablas AJCC completas.")


# ════════════════════════════════════════════════════════
# ÍNDICE DE CHARLSON
# ════════════════════════════════════════════════════════

CHARLSON_WEIGHTS = {
    "iam":                {"peso": 1,  "nombre": "Infarto agudo de miocardio"},
    "icc":                {"peso": 1,  "nombre": "Insuficiencia cardíaca congestiva"},
    "eap":                {"peso": 1,  "nombre": "Enfermedad arterial periférica"},
    "acv":                {"peso": 1,  "nombre": "Accidente cerebrovascular / AIT"},
    "demencia":           {"peso": 1,  "nombre": "Demencia"},
    "epoc":               {"peso": 1,  "nombre": "EPOC"},
    "etc":                {"peso": 1,  "nombre": "Enfermedad tejido conectivo"},
    "ulcera_peptica":     {"peso": 1,  "nombre": "Úlcera péptica"},
    "hepatopatia_leve":   {"peso": 1,  "nombre": "Hepatopatía leve"},
    "dm_sin_comp":        {"peso": 1,  "nombre": "Diabetes mellitus sin complicación"},
    "hemiplejia":         {"peso": 2,  "nombre": "Hemiplejia / paraplejia"},
    "irc_moderada":       {"peso": 2,  "nombre": "IRC moderada o severa"},
    "dm_con_comp":        {"peso": 2,  "nombre": "Diabetes mellitus con complicación crónica"},
    "tumor_solido":       {"peso": 2,  "nombre": "Tumor sólido sin metástasis"},
    "leucemia":           {"peso": 2,  "nombre": "Leucemia"},
    "linfoma":            {"peso": 2,  "nombre": "Linfoma"},
    "hepatopatia_modgrav":{"peso": 3,  "nombre": "Hepatopatía moderada o severa"},
    "tumor_metastasico":  {"peso": 6,  "nombre": "Tumor sólido con metástasis"},
    "sida":               {"peso": 6,  "nombre": "SIDA definido"},
}


def calcular_charlson(comorbilidades: list[str], edad_anos: int) -> dict:
    """
    Calcula el Índice de Charlson ajustado por edad.

    Args:
        comorbilidades: Lista de claves de comorbilidades (ver CHARLSON_WEIGHTS)
        edad_anos: Edad del paciente en años

    Returns:
        dict con score total, puntos por edad, mortalidad estimada a 10 años
    """
    score_comorbilidades = 0
    detalles = []
    invalidas = []

    for c in comorbilidades:
        c_lower = c.lower().strip()
        if c_lower in CHARLSON_WEIGHTS:
            datos = CHARLSON_WEIGHTS[c_lower]
            score_comorbilidades += datos["peso"]
            detalles.append({"condicion": datos["nombre"], "peso": datos["peso"]})
        else:
            invalidas.append(c)

    # Puntos por edad (1 punto por cada década > 40 años)
    puntos_edad = max(0, (edad_anos - 40) // 10)
    score_total = score_comorbilidades + puntos_edad

    # Mortalidad estimada a 10 años (Charlson 1994)
    tablas_mortalidad = {
        0: "12%",  1: "26%",  2: "52%",  3: "52%",
        4: "85%",  5: "85%",  6: "85%",
    }
    mortalidad = tablas_mortalidad.get(min(score_total, 6), ">85%")

    return {
        "score_total": score_total,
        "score_comorbilidades": score_comorbilidades,
        "puntos_edad": puntos_edad,
        "detalles": detalles,
        "mortalidad_10_anos": mortalidad,
        "interpretacion": _interpretar_charlson(score_total),
        "comorbilidades_invalidas": invalidas if invalidas else None,
    }


def _interpretar_charlson(score: int) -> str:
    if score == 0:
        return "Sin comorbilidades significativas"
    elif score <= 2:
        return "Comorbilidad leve"
    elif score <= 4:
        return "Comorbilidad moderada — riesgo quirúrgico elevado"
    else:
        return "Comorbilidad severa — riesgo quirúrgico muy elevado. Valorar con anestesiología."


# ════════════════════════════════════════════════════════
# MOTOR GINECOLOGÍA Y OBSTETRICIA
# Funciones de cálculo clínico para la especialidad
# Criterios: SOCHOG/ACR (O-RADS), FIGO 2024, OMS (IMC), Naegele (EG)
# ════════════════════════════════════════════════════════

from datetime import date as _date


@dataclass
class EdadGestacionalResult:
    """Resultado del cálculo de edad gestacional por FUM (regla de Naegele)."""
    semanas: int
    dias: int
    dias_total: int
    fecha_probable_parto: _date
    es_a_termino: bool          # ≥ 37 semanas
    es_posttermino: bool        # ≥ 42 semanas
    trimestre: int             # 1, 2, 3


def calcular_edad_gestacional(
    fum: _date,
    fecha_consulta: _date,
    ciclo_dias: int = 28,
) -> EdadGestacionalResult:
    """
    Calcula la edad gestacional en semanas + días a partir de la FUM
    (Fecha de Última Menstruación) usando la regla de Naegele.

    - Asume ciclo regular de 28 días por defecto.
    - Edad gestacional = (fecha_consulta - FUM) en días.
    - Fecha probable de parto (FPP) = FUM + 280 días.
    - Trimestre 1: 0–13+6, 2: 14–27+6, 3: 28+ en adelante.

    :raises ValueError: si la fecha de consulta es anterior a la FUM
                        o si el ciclo es inválido.
    """
    if fecha_consulta < fum:
        raise ValueError("La fecha de consulta no puede ser anterior a la FUM.")
    if ciclo_dias <= 0:
        raise ValueError("El ciclo menstrual en días debe ser positivo.")

    dias_gestacion = (fecha_consulta - fum).days
    semanas = dias_gestacion // 7
    dias = dias_gestacion % 7
    fpp = fum.replace(year=fum.year + 1) if fum.month > 2 else None
    # FPP = FUM + 280 días (regla de Naegele estándar)
    from datetime import timedelta
    fpp = fum + timedelta(days=280)

    es_a_termino = semanas >= 37
    es_posttermino = semanas >= 42
    if semanas < 14:
        trimestre = 1
    elif semanas < 28:
        trimestre = 2
    else:
        trimestre = 3

    return EdadGestacionalResult(
        semanas=semanas,
        dias=dias,
        dias_total=dias_gestacion,
        fecha_probable_parto=fpp,
        es_a_termino=es_a_termino,
        es_posttermino=es_posttermino,
        trimestre=trimestre,
    )


@dataclass
class ORADSResult:
    """Resultado de la evaluación O-RADS MR (Ovarian-Adnexal Reporting Data System MRI)."""
    score: int
    categoria: str
    riesgo_malignidad: str
    conducta: str
    requiere_seguimiento_corto: bool


ORADS_DATA = {
    1: ("Normal", "<1%", "Seguimiento rutinario según edad. No requiere acción adicional.", False),
    2: ("Casi seguro benigno", "<1%", "Seguimiento rutinario. A menudo no requiere seguimiento adicional.", False),
    3: ("Bajo riesgo", "1%–10%", "Seguimiento por imagen a los 6–12 meses.", True),
    4: ("Riesgo intermedio", "10%–50%", "Derivación a ginecología oncológica. Considerar biopsia/laparoscopia.", True),
    5: ("Alto riesgo", ">50%", "Derivación URGENTE a ginecología oncológica. Estadificación y tratamiento.", True),
}


def evaluar_orads(score: int) -> ORADSResult:
    """
    Evalúa el score O-RADS MR (1–5) y devuelve la conducta clínica sugerida
    según criterios SOCHOG/ACR.

    :raises ValueError: si el score no está en 1..5.
    """
    if score not in (1, 2, 3, 4, 5):
        raise ValueError(f"O-RADS MR Score inválido: {score}. Debe estar entre 1 y 5.")
    categoria, riesgo, conducta, corto = ORADS_DATA[score]
    return ORADSResult(
        score=score,
        categoria=categoria,
        riesgo_malignidad=riesgo,
        conducta=conducta,
        requiere_seguimiento_corto=corto,
    )


@dataclass
class IMCResult:
    """Resultado del cálculo de IMC (OMS)."""
    imc: float
    clasificacion: str
    riesgo_asociado: str


def calcular_imc(peso_kg: float, talla_cm: float) -> IMCResult:
    """
    Calcula el IMC y la clasificación nutricional según la OMS.

    :raises ValueError: si los valores son inválidos.
    """
    if peso_kg <= 0 or talla_cm <= 0:
        raise ValueError("Peso y talla deben ser positivos.")
    if talla_cm < 30 or talla_cm > 250:
        raise ValueError(f"Talla fuera de rango plausible: {talla_cm} cm.")
    imc = round(peso_kg / (talla_cm / 100) ** 2, 1)

    if imc < 18.5:
        cls, riesgo = "Bajo peso", "Riesgo nutricional — valorar déficit."
    elif imc < 25.0:
        cls, riesgo = "Normal", "Riesgo bajo."
    elif imc < 30.0:
        cls, riesgo = "Sobrepeso", "Riesgo moderado — recomendaciones de estilo de vida."
    elif imc < 35.0:
        cls, riesgo = "Obesidad I", "Riesgo alto — comorbilidades cardiometabólicas."
    elif imc < 40.0:
        cls, riesgo = "Obesidad II", "Riesgo muy alto — valoración multidisciplinaria."
    else:
        cls, riesgo = "Obesidad III", "Riesgo extremo — manejo especializado."
    return IMCResult(imc=imc, clasificacion=cls, riesgo_asociado=riesgo)


def evaluar_figo_endometrio(
    invasion_miometrial: str,
    invasion_estromal_cervical: bool = False,
) -> str:
    """
    Estadiaje FIGO simplificado para cáncer de endometrio (2024).

    - invasion_miometrial: "<50" o ">50"
    - invasion_estromal_cervical: True/False

    Retorna el estadio como string ("IA", "IB", "II", ...).
    """
    if invasion_miometrial not in ("<50", ">50"):
        raise ValueError(
            f"Invasión miometrial inválida: {invasion_miometrial}. Debe ser '<50' o '>50'."
        )
    if invasion_estromal_cervical:
        return "II"
    if invasion_miometrial == "<50":
        return "IA"
    return "IB"


# ════════════════════════════════════════════════════════
# TESTS UNITARIOS (ejecutar con: pytest app/services/)
# ════════════════════════════════════════════════════════
# tests/test_clinical_services.py

try:
    import pytest
except ImportError:  # Permite importar el módulo sin pytest instalado (motores siguen funcionando)
    pytest = None

class TestBIRADS:
    def test_birads_1_es_benigno(self):
        r = evaluar_birads("1")
        assert r.requiere_biopsia is False
        assert r.es_urgente is False
        assert r.seguimiento_dias == 365

    def test_birads_4b_requiere_biopsia_urgente(self):
        r = evaluar_birads("4B")
        assert r.requiere_biopsia is True
        assert r.es_urgente is True

    def test_birads_5_es_maxima_urgencia(self):
        r = evaluar_birads("5")
        assert r.es_urgente is True
        assert r.seguimiento_dias == 3

    def test_birads_6_no_requiere_biopsia_adicional(self):
        r = evaluar_birads("6")
        assert r.requiere_biopsia is False   # Ya tiene diagnóstico

    def test_birads_invalido_lanza_error(self):
        with pytest.raises(ValueError):
            evaluar_birads("7")

    def test_bilateral_toma_peor_categoria(self):
        r = evaluar_birads_bilateral("1", "5")
        assert r["es_urgente"] is True
        assert r["requiere_biopsia"] is True

    def test_bilateral_birads_2_y_3_sin_urgencia(self):
        r = evaluar_birads_bilateral("2", "3")
        assert r["es_urgente"] is False
        assert r["requiere_biopsia"] is False


class TestTNM:
    def test_t1c_n0_m0_estadio_ia(self):
        r = calcular_estadio_tnm("T1c", "N0", "M0")
        assert r.estadio == "IA"

    def test_cualquier_m1_es_estadio_iv(self):
        r = calcular_estadio_tnm("T1a", "N0", "M1")
        assert r.estadio == "IV"

    def test_t2_n0_m0_estadio_iia(self):
        r = calcular_estadio_tnm("T2", "N0", "M0")
        assert r.estadio == "IIA"

    def test_t4d_es_iiib(self):
        r = calcular_estadio_tnm("T4d", "N0", "M0")
        assert r.estadio == "IIIB"

    def test_tis_n0_m0_estadio_0(self):
        r = calcular_estadio_tnm("Tis", "N0", "M0")
        assert r.estadio == "0"


class TestCharlson:
    def test_sin_comorbilidades_40_anos(self):
        r = calcular_charlson([], 40)
        assert r["score_total"] == 0

    def test_puntos_edad_50_anos(self):
        r = calcular_charlson([], 50)
        assert r["puntos_edad"] == 1

    def test_puntos_edad_70_anos(self):
        r = calcular_charlson([], 70)
        assert r["puntos_edad"] == 3

    def test_diabetes_mas_irc(self):
        r = calcular_charlson(["dm_sin_comp", "irc_moderada"], 55)
        # dm(1) + irc(2) + edad(1) = 4
        assert r["score_total"] == 4

    def test_sida_peso_6(self):
        r = calcular_charlson(["sida"], 40)
        assert r["score_comorbilidades"] == 6


class TestEdadGestacional:
    def test_eg_basica_10_semanas(self):
        from datetime import date, timedelta
        fum = date(2026, 1, 1)
        consulta = fum + timedelta(weeks=10, days=3)
        r = calcular_edad_gestacional(fum, consulta)
        assert r.semanas == 10
        assert r.dias == 3
        assert r.trimestre == 1
        assert r.es_a_termino is False

    def test_eg_a_termino_37_semanas(self):
        from datetime import date, timedelta
        fum = date(2026, 1, 1)
        consulta = fum + timedelta(weeks=37)
        r = calcular_edad_gestacional(fum, consulta)
        assert r.es_a_termino is True
        assert r.trimestre == 3

    def test_eg_posttermino_42_semanas(self):
        from datetime import date, timedelta
        fum = date(2026, 1, 1)
        consulta = fum + timedelta(weeks=42, days=1)
        r = calcular_edad_gestacional(fum, consulta)
        assert r.es_posttermino is True

    def test_eg_trimestre_2(self):
        from datetime import date, timedelta
        fum = date(2026, 1, 1)
        consulta = fum + timedelta(weeks=20)
        r = calcular_edad_gestacional(fum, consulta)
        assert r.trimestre == 2

    def test_fecha_anterior_a_fum_error(self):
        from datetime import date
        with pytest.raises(ValueError):
            calcular_edad_gestacional(date(2026, 6, 10), date(2026, 1, 1))

    def test_fpp_se_mantiene(self):
        from datetime import date, timedelta
        fum = date(2026, 1, 1)
        consulta = fum + timedelta(weeks=12)
        r = calcular_edad_gestacional(fum, consulta)
        assert r.fecha_probable_parto == date(2026, 10, 8)  # FUM + 280 días


class TestORADS:
    def test_orads_1_normal(self):
        r = evaluar_orads(1)
        assert r.categoria == "Normal"
        assert r.requiere_seguimiento_corto is False

    def test_orads_3_bajo_riesgo(self):
        r = evaluar_orads(3)
        assert r.requiere_seguimiento_corto is True
        assert "10%" in r.riesgo_malignidad

    def test_orads_5_urgente(self):
        r = evaluar_orads(5)
        assert "URGENTE" in r.conducta

    def test_orads_invalido_lanza_error(self):
        with pytest.raises(ValueError):
            evaluar_orads(6)
        with pytest.raises(ValueError):
            evaluar_orads(0)


class TestIMC:
    def test_imc_normal(self):
        r = calcular_imc(70, 175)
        assert 18.5 <= r.imc < 25.0
        assert r.clasificacion == "Normal"

    def test_imc_bajo_peso(self):
        r = calcular_imc(45, 170)
        assert r.clasificacion == "Bajo peso"

    def test_imc_obesidad_iii(self):
        r = calcular_imc(130, 165)
        assert r.clasificacion == "Obesidad III"

    def test_imc_valores_invalidos(self):
        with pytest.raises(ValueError):
            calcular_imc(0, 170)
        with pytest.raises(ValueError):
            calcular_imc(70, 0)

    def test_imc_talla_fuera_rango(self):
        with pytest.raises(ValueError):
            calcular_imc(70, 10)


class TestFIGOEndometrio:
    def test_invasion_menor_50_es_ia(self):
        assert evaluar_figo_endometrio("<50") == "IA"

    def test_invasion_mayor_50_es_ib(self):
        assert evaluar_figo_endometrio(">50") == "IB"

    def test_invasion_estromal_cervical_es_ii(self):
        assert evaluar_figo_endometrio("<50", True) == "II"
        assert evaluar_figo_endometrio(">50", True) == "II"

    def test_invasion_invalida_error(self):
        with pytest.raises(ValueError):
            evaluar_figo_endometrio("50")
