# ═══════════════════════════════════════════════════════════
# app/services/report_svg.py — Diagramas SVG inline para PDF
# HCE-MedPro v2.0
#
# Diseñados con geometría limpia y rellenos planos para máxima
# nitidez y velocidad de renderizado en WeasyPrint (sin filtros CSS).
# ═══════════════════════════════════════════════════════════
from __future__ import annotations

from typing import Any


# ── Mastograma Bilateral SVG ─────────────────────────────────
_CUADRANTES_COORDS = {
    "CSE": ("CSE", 62, 72),
    "CSI": ("CSI", 118, 72),
    "CII": ("CII", 118, 128),
    "CIE": ("CIE", 62, 128),
    "retroareolar": ("RA", 90, 100),
}


def _mama_tiene_hallazgo(cuadrantes: dict[str, Any], key: str) -> tuple[bool, int]:
    data = cuadrantes.get(key)
    if not isinstance(data, dict):
        return False, 0
    hallazgos = data.get("hallazgos") or []
    tiene = bool(data.get("tiene_hallazgo")) or len(hallazgos) > 0
    return tiene, len(hallazgos)


def _render_mama_svg(titulo: str, lateral: str, mama: dict[str, Any] | None) -> str:
    mama = mama or {}
    cuadrantes = mama.get("cuadrantes") or {}

    circulos = []
    for key, (abrev, base_cx, cy) in _CUADRANTES_COORDS.items():
        # Espejar horizontalmente para la mama izquierda (misma convención que Mastograma.tsx)
        cx = 180 - base_cx if lateral == "izq" else base_cx
        tiene, count = _mama_tiene_hallazgo(cuadrantes, key)
        fill = "#e11d48" if tiene else "#e0f2fe"
        stroke = "#be123c" if tiene else "#64748b"
        text_color = "#ffffff" if tiene else "#334155"
        r = 22 if key != "retroareolar" else 17

        circulos.append(
            f'<circle cx="{cx}" cy="{cy}" r="{r}" fill="{fill}" fill-opacity="{0.82 if tiene else 0.55}" '
            f'stroke="{stroke}" stroke-width="1.2"/>'
            f'<text x="{cx}" y="{cy + 4}" text-anchor="middle" font-size="9" font-weight="bold" fill="{text_color}">{abrev}</text>'
        )
        if tiene and count > 0:
            circulos.append(
                f'<circle cx="{cx + r - 4}" cy="{cy - r + 4}" r="7" fill="#7f1d1d" stroke="#ffffff" stroke-width="1"/>'
                f'<text x="{cx + r - 4}" y="{cy - r + 7}" text-anchor="middle" font-size="7" font-weight="bold" fill="#ffffff">{count}</text>'
            )

    piel = mama.get("piel") or "Normal"
    pezon = mama.get("pezon") or "Normal"
    simetria = mama.get("simetria") or "Simétrica"

    return f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="180" height="210" viewBox="0 0 180 210" style="display:block; margin:0 auto;">
      <ellipse cx="90" cy="100" rx="68" ry="74" fill="#fce7f3" stroke="#9d174d" stroke-width="1.6"/>
      <line x1="90" y1="22" x2="90" y2="178" stroke="#9d174d" stroke-width="0.8" stroke-dasharray="3,3" stroke-opacity="0.6"/>
      <line x1="18" y1="100" x2="162" y2="100" stroke="#9d174d" stroke-width="0.8" stroke-dasharray="3,3" stroke-opacity="0.6"/>
      {''.join(circulos)}
      <text x="90" y="191" text-anchor="middle" font-size="10" font-weight="bold" fill="#3b0764">{titulo}</text>
      <text x="90" y="204" text-anchor="middle" font-size="7.5" fill="#475569">Piel: {piel} | Pezón: {pezon} | {simetria}</text>
    </svg>"""


def generar_svg_mastograma(mastograma_data: dict[str, Any] | None) -> str:
    """Genera el bloque HTML con SVG bilateral del Mastograma para incrustar en PDF."""
    if not isinstance(mastograma_data, dict):
        return ""
    der = mastograma_data.get("mama_derecha") or {}
    izq = mastograma_data.get("mama_izquierda") or {}
    svg_der = _render_mama_svg("MAMA DERECHA", "der", der)
    svg_izq = _render_mama_svg("MAMA IZQUIERDA", "izq", izq)

    return f"""
    <div style="border:1px solid #e2d9f3; border-radius:6px; padding:8px; background:#faf9ff; margin-bottom:8px;">
      <table style="width:100%; border-collapse:collapse; margin:0;">
        <tr>
          <td style="width:50%; text-align:center; border:none; background:transparent; padding:4px;">{svg_der}</td>
          <td style="width:50%; text-align:center; border:none; background:transparent; padding:4px;">{svg_izq}</td>
        </tr>
      </table>
      <div style="text-align:center; font-size:7.5pt; color:#64748b; margin-top:2px;">
        <span style="display:inline-block; width:8px; height:8px; background:#e11d48; border-radius:50%; margin-right:3px;"></span>Con hallazgo registrado
        &nbsp;&nbsp;&nbsp;
        <span style="display:inline-block; width:8px; height:8px; background:#e0f2fe; border:1px solid #64748b; border-radius:50%; margin-right:3px;"></span>Sin hallazgos
        &nbsp;&nbsp;&nbsp;(RA = Retroareolar)
      </div>
    </div>"""


# ── Diagrama Pélvico Anatómico SVG ───────────────────────────
_ZONAS_PELVIS_SVG = {
    "anexo_der": (82, 78, "Anexo Der."),
    "anexo_izq": (238, 78, "Anexo Izq."),
    "uterino": (160, 82, "Útero"),
    "endometrio": (160, 62, "Endometrio"),
    "fondo_saco": (160, 110, "Douglas"),
    "cervix": (160, 134, "Cérvix"),
    "vagina": (160, 166, "Vagina"),
    "genitales_ext": (160, 200, "Vulva"),
}


def generar_svg_pelvis(examen_pelvico: Any) -> str:
    """Genera un diagrama pélvico vectorial limpio con pines de hallazgos para PDF."""
    hallazgos: list[dict[str, Any]] = []
    if isinstance(examen_pelvico, dict):
        hallazgos = examen_pelvico.get("hallazgos") or []
    elif isinstance(examen_pelvico, list):
        hallazgos = examen_pelvico

    conteos: dict[str, int] = {}
    for h in hallazgos:
        if isinstance(h, dict):
            loc = h.get("localizacion") or ""
            conteos[loc] = conteos.get(loc, 0) + 1

    def _color(zona: str, default: str) -> str:
        return "#e11d48" if conteos.get(zona, 0) > 0 else default

    pins = []
    for zona, (x, y, _label) in _ZONAS_PELVIS_SVG.items():
        cnt = conteos.get(zona, 0)
        if cnt > 0:
            pins.append(
                f'<circle cx="{x}" cy="{y}" r="10" fill="#be123c" stroke="#ffffff" stroke-width="1.6"/>'
                f'<text x="{x}" y="{y + 3.5}" text-anchor="middle" font-size="9" font-weight="bold" fill="#ffffff">{cnt}</text>'
            )

    svg = f"""
    <svg xmlns="http://www.w3.org/2000/svg" width="320" height="225" viewBox="0 0 320 225" style="display:block; margin:0 auto;">
      <rect x="2" y="2" width="316" height="221" rx="8" fill="#faf9ff" stroke="#e2d9f3" stroke-width="1"/>
      <!-- Trompas -->
      <path d="M128,72 C108,58 92,62 82,78" fill="none" stroke="{_color('anexo_der', '#0891b2')}" stroke-width="5" stroke-linecap="round"/>
      <path d="M192,72 C212,58 228,62 238,78" fill="none" stroke="{_color('anexo_izq', '#0891b2')}" stroke-width="5" stroke-linecap="round"/>
      <!-- Ovarios -->
      <ellipse cx="82" cy="82" rx="18" ry="12" fill="{_color('anexo_der', '#cffafe')}" stroke="#0891b2" stroke-width="1.5"/>
      <ellipse cx="238" cy="82" rx="18" ry="12" fill="{_color('anexo_izq', '#cffafe')}" stroke="#0891b2" stroke-width="1.5"/>
      <!-- Cuerpo Uterino -->
      <path d="M124,62 C124,42 196,42 196,62 C196,95 180,115 174,126 L146,126 C140,115 124,95 124,62 Z"
            fill="{_color('uterino', '#ffe4e6')}" stroke="#be123c" stroke-width="1.5"/>
      <!-- Cavidad Endometrial -->
      <path d="M142,64 C142,54 178,54 178,64 C178,78 168,94 160,104 C152,94 142,78 142,64 Z"
            fill="{_color('endometrio', '#fecdd3')}" stroke="#e11d48" stroke-width="1"/>
      <!-- Fondo de Saco -->
      <ellipse cx="160" cy="112" rx="22" ry="7" fill="{_color('fondo_saco', '#fef3c7')}" stroke="#d97706" stroke-width="1" stroke-dasharray="3,2"/>
      <!-- Cérvix -->
      <rect x="142" y="126" width="36" height="18" rx="6" fill="{_color('cervix', '#f5d0fe')}" stroke="#9333ea" stroke-width="1.5"/>
      <!-- Canal Vaginal -->
      <rect x="148" y="144" width="24" height="40" rx="5" fill="{_color('vagina', '#ede9fe')}" stroke="#6d28d9" stroke-width="1.5"/>
      <!-- Genitales Externos / Vulva -->
      <ellipse cx="160" cy="200" rx="28" ry="13" fill="{_color('genitales_ext', '#fce7f3')}" stroke="#db2777" stroke-width="1.5"/>
      <!-- Etiquetas anatómicas -->
      <text x="48" y="106" text-anchor="middle" font-size="8" fill="#334155">Anexo Der.</text>
      <text x="272" y="106" text-anchor="middle" font-size="8" fill="#334155">Anexo Izq.</text>
      <text x="160" y="34" text-anchor="middle" font-size="8.5" font-weight="bold" fill="#881337">Cuerpo Uterino / Endometrio</text>
      <text x="218" y="138" text-anchor="start" font-size="8" fill="#6b21a8">Cérvix (OCE)</text>
      <text x="218" y="168" text-anchor="start" font-size="8" fill="#5b21b6">Canal Vaginal</text>
      <text x="218" y="203" text-anchor="start" font-size="8" fill="#9d174d">Vulva / Externos</text>
      {''.join(pins)}
    </svg>"""

    return f"""
    <div style="text-align:center; margin-bottom:8px;">
      {svg}
      <div style="font-size:7.5pt; color:#64748b; margin-top:3px;">
        Los marcadores rojos indican la cantidad de hallazgos registrados por región anatómica.
      </div>
    </div>"""
