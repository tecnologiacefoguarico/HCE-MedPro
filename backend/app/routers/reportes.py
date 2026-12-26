# ═══════════════════════════════════════════════════════════
# app/routers/reportes.py — Generación de Informes PDF
# HCE-MedPro v2.0
#
# Endpoints:
#   GET  /reportes/mastologia/{id_consulta}  → PDF individual Mastología
#   GET  /reportes/cirugia/{id_consulta}     → PDF individual Cirugía General
#   GET  /reportes/ginecologia/{id_consulta} → PDF individual Ginecología y Obstetricia
#   GET  /reportes/paciente/{id_paciente}    → PDF Expediente Cronológico Completo
#        Filtros opcionales: ?especialidad=...&desde=YYYY-MM-DD&hasta=YYYY-MM-DD&incluir_borradores=true
#
# Motor PDF: WeasyPrint (HTML + CSS + SVG inline → PDF binario %PDF-)
# Seguridad: JWT obligatorio (Header Bearer o ?token=)
# Auditoría: Registro inmutable de cada generación en audit_logs
# ═══════════════════════════════════════════════════════════
from __future__ import annotations

import base64
import html as _html
import io
import logging
import uuid
from datetime import datetime, timezone, date, time
from typing import Any, Optional

from fastapi import APIRouter, Depends, HTTPException, Query, Request
from fastapi.responses import StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.database import get_db
from app.models.audit_log import AccionAudit
from app.models.models import (
    AdjuntoConsulta,
    Consulta,
    ConsultaCirugiaGeneral,
    ConsultaGinecologiaObstetricia,
    ConsultaMastologia,
    EstudioDICOM,
    Paciente,
    StudySnapshot,
)
from app.models.usuario import Usuario
from app.services.audit_service import registrar_evento
from app.services.clinical_services import calcular_edad_gestacional
from app.services.report_svg import generar_svg_mastograma, generar_svg_pelvis
from app.utils.security import get_current_user_from_request

router = APIRouter(prefix="/reportes", tags=["Informes / Reportes PDF"])
logger = logging.getLogger(__name__)


# ─────────────────────────────────────────────────────────────
# Motor PDF: WeasyPrint (sin @import externo para operación offline)
# ─────────────────────────────────────────────────────────────
def _generar_pdf_bytes(html_str: str) -> tuple[bytes, str]:
    """Convierte HTML a PDF binario con WeasyPrint. Fallback a HTML si falla."""
    try:
        from weasyprint import HTML  # type: ignore

        pdf_bytes = HTML(string=html_str, base_url=None).write_pdf()
        return pdf_bytes, "application/pdf"
    except Exception as e:
        logger.warning(f"⚠️ WeasyPrint falló al generar PDF ({e}) — devolviendo HTML fallback")
        return html_str.encode("utf-8"), "text/html; charset=utf-8"


# ─────────────────────────────────────────────────────────────
# CSS compartido para impresión médica limpia en WeasyPrint
# ─────────────────────────────────────────────────────────────
CSS_INFORME = """
* { box-sizing: border-box; margin: 0; padding: 0; }
body {
    font-family: 'DejaVu Sans', 'Liberation Sans', Arial, Helvetica, sans-serif;
    font-size: 9.5pt;
    color: #1e293b;
    line-height: 1.42;
}
@page {
    size: letter;
    margin: 1.5cm 1.6cm 1.7cm 1.6cm;
    @bottom-left {
        content: "HCE-MedPro v2.0 — Documento clínico confidencial";
        font-size: 7.5pt;
        color: #64748b;
    }
    @bottom-right {
        content: "Página " counter(page) " de " counter(pages);
        font-size: 7.5pt;
        color: #64748b;
    }
}
.header {
    border-bottom: 3px solid #0f766e;
    padding-bottom: 10px;
    margin-bottom: 14px;
}
.header-table { width: 100%; border-collapse: collapse; margin: 0; }
.header-table td { border: none; background: transparent; padding: 0; vertical-align: top; }
.logo-area h1 { font-size: 16pt; font-weight: bold; color: #0f766e; margin-bottom: 2px; }
.logo-area p { font-size: 8pt; color: #475569; }
.header-right { text-align: right; font-size: 8pt; color: #334155; }
.header-right .nro-informe { font-size: 10pt; font-weight: bold; color: #0f766e; }

.paciente-box {
    background: #f0fdfa;
    border-left: 4px solid #0f766e;
    border-top: 1px solid #ccfbf1;
    border-right: 1px solid #ccfbf1;
    border-bottom: 1px solid #ccfbf1;
    padding: 10px 14px;
    margin-bottom: 14px;
    border-radius: 0 6px 6px 0;
}
.paciente-box h2 { font-size: 12pt; font-weight: bold; color: #134e4a; margin-bottom: 6px; }
.meta-table { width: 100%; border-collapse: collapse; margin: 0; }
.meta-table td {
    border: none;
    background: transparent;
    padding: 2px 8px 2px 0;
    font-size: 8.5pt;
    width: 33.3%;
    vertical-align: top;
}
.meta-table strong {
    display: block;
    font-size: 7pt;
    color: #0f766e;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}

.kpi-table { width: 100%; border-collapse: separate; border-spacing: 6px 0; margin: 0 -6px 14px -6px; }
.kpi-cell {
    background: #f8fafc;
    border: 1px solid #cbd5e1;
    border-radius: 6px;
    padding: 8px 10px;
    text-align: center;
    width: 25%;
}
.kpi-val { font-size: 13pt; font-weight: bold; color: #0f766e; }
.kpi-lbl { font-size: 7pt; text-transform: uppercase; color: #64748b; font-weight: bold; }

section { margin-bottom: 12px; page-break-inside: avoid; }
section.allow-break { page-break-inside: auto; }
section h3, .section-title {
    font-size: 9.5pt;
    font-weight: bold;
    color: #0f766e;
    border-bottom: 1.5px solid #cbd5e1;
    padding-bottom: 3px;
    margin-bottom: 7px;
    text-transform: uppercase;
    letter-spacing: 0.04em;
}
.subhead { font-size: 8.5pt; font-weight: bold; color: #334155; margin: 8px 0 4px 0; }

.field-box {
    background: #f8fafc;
    border: 1px solid #e2e8f0;
    border-radius: 4px;
    padding: 6px 9px;
    margin-bottom: 6px;
}
.field-label, .label {
    font-size: 7pt;
    font-weight: bold;
    color: #0f766e;
    text-transform: uppercase;
    letter-spacing: 0.03em;
    display: block;
    margin-bottom: 2px;
}
.field-value, .value { font-size: 9pt; color: #0f172a; }
.pre { white-space: pre-wrap; }

.two-col { width: 100%; border-collapse: collapse; margin: 0; }
.two-col > tbody > tr > td {
    border: none;
    background: transparent;
    padding: 0 8px 4px 0;
    width: 50%;
    vertical-align: top;
}
.three-col { width: 100%; border-collapse: collapse; margin: 0; }
.three-col > tbody > tr > td {
    border: none;
    background: transparent;
    padding: 0 8px 4px 0;
    width: 33.3%;
    vertical-align: top;
}

.badge {
    display: inline-block;
    padding: 2px 8px;
    border-radius: 10px;
    font-size: 8pt;
    font-weight: bold;
}
.badge-birads { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
.badge-birads.alto { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
.badge-estadio { background: #ede9fe; color: #5b21b6; border: 1px solid #c4b5fd; }
.badge-asa { background: #dbeafe; color: #1e40af; border: 1px solid #93c5fd; }
.badge-asa.alto { background: #fee2e2; color: #991b1b; border: 1px solid #fca5a5; }
.badge-ok { background: #dcfce7; color: #166534; border: 1px solid #86efac; }
.badge-warn { background: #fef3c7; color: #92400e; border: 1px solid #fcd34d; }
.badge-esp-mast { background: #ede9fe; color: #5b21b6; }
.badge-esp-cir { background: #fce7f3; color: #9d174d; }
.badge-esp-gin { background: #ffedd5; color: #c2410c; }

.alerta {
    background: #fef2f2;
    border: 1px solid #fca5a5;
    border-left: 3px solid #dc2626;
    border-radius: 4px;
    padding: 6px 10px;
    color: #991b1b;
    font-size: 8.5pt;
    font-weight: bold;
    margin-bottom: 6px;
}
.conducta {
    background: #f0fdf4;
    border: 1px solid #86efac;
    border-left: 3px solid #16a34a;
    border-radius: 4px;
    padding: 6px 10px;
    color: #14532d;
    font-size: 8.5pt;
    margin-bottom: 6px;
    white-space: pre-wrap;
}

table.grid-table, table.data-table {
    width: 100%;
    border-collapse: collapse;
    font-size: 8.5pt;
    margin-top: 4px;
    margin-bottom: 6px;
}
table.grid-table th, table.data-table th {
    background: #f1f5f9;
    color: #0f172a;
    font-size: 7.3pt;
    text-transform: uppercase;
    padding: 5px 6px;
    text-align: left;
    font-weight: bold;
    border-bottom: 1.5px solid #cbd5e1;
}
table.grid-table td, table.data-table td {
    padding: 4px 6px;
    border-bottom: 1px solid #e2e8f0;
    vertical-align: top;
}
table.grid-table tr:nth-child(even) td, table.data-table tr:nth-child(even) td { background: #fafafa; }

table.table-compact { width: 100%; border-collapse: collapse; font-size: 8.5pt; }
table.table-compact td { padding: 3px 6px; border-bottom: 1px solid #e2e8f0; vertical-align: top; }
table.table-compact .td-label { font-weight: bold; color: #334155; width: 32%; background: #f8fafc; }

.consulta-card {
    border: 1.5px solid #cbd5e1;
    border-radius: 6px;
    margin-bottom: 16px;
    overflow: hidden;
    page-break-before: auto;
}
.consulta-card-header {
    background: #0f766e;
    color: #ffffff;
    padding: 7px 12px;
    font-size: 9pt;
    font-weight: bold;
}
.consulta-card-header.mast { background: #6d28d9; }
.consulta-card-header.cir { background: #be185d; }
.consulta-card-header.gin { background: #c2410c; }
.consulta-card-body { padding: 10px 12px; }

.firma-box {
    margin-top: 26px;
    width: 100%;
    border-collapse: collapse;
    page-break-inside: avoid;
}
.firma-box td {
    width: 50%;
    padding: 0 18px;
    text-align: center;
    vertical-align: top;
    border: none;
    background: transparent;
}
.firma-linea {
    border-top: 1px solid #1e293b;
    padding-top: 5px;
    font-size: 8pt;
}
.footer {
    margin-top: 18px;
    padding-top: 6px;
    border-top: 1px solid #cbd5e1;
    font-size: 7.2pt;
    color: #64748b;
    text-align: center;
}
.muted { color: #64748b; font-style: italic; }
"""


# ─────────────────────────────────────────────────────────────
# Helpers internos de formato y escape seguro
# ─────────────────────────────────────────────────────────────
def _esc(v: Any) -> str:
    return _html.escape(str(v), quote=True) if v is not None else ""


def _val(v: Any, fallback: str = "—") -> str:
    if v is None or v == "":
        return fallback
    return _esc(v)


def si_no(v: Any) -> str:
    if v is True:
        return "Sí"
    if v is False:
        return "No"
    return "No registrado"


def _fecha(dt: Any) -> str:
    if dt is None:
        return "—"
    if isinstance(dt, datetime):
        return dt.strftime("%d/%m/%Y %H:%M")
    if isinstance(dt, date):
        return dt.strftime("%d/%m/%Y")
    return _esc(dt)


def _birads_clase(birads: str | None) -> str:
    if birads in ("4A", "4B", "4C", "5", "6"):
        return "badge badge-birads alto"
    return "badge badge-birads"


def _asa_clase(asa: str | None) -> str:
    if asa in ("ASA IV", "ASA V"):
        return "badge badge-asa alto"
    return "badge badge-asa"


def _header_html(titulo: str, subtitulo: str, nro_informe: str, fecha: str) -> str:
    return f"""
    <div class="header">
        <table class="header-table">
            <tr>
                <td class="logo-area" style="width:55%">
                    <h1>HCE-MedPro</h1>
                    <p>Sistema de Historia Clínica Electrónica On-Premise</p>
                    <p>Mastología &middot; Cirugía General &middot; Ginecología y Obstetricia</p>
                </td>
                <td class="header-right" style="width:45%">
                    <div class="nro-informe">{_esc(nro_informe)}</div>
                    <div><strong>{_esc(titulo)}</strong></div>
                    <div style="color:#64748b">{_esc(subtitulo)}</div>
                    <div>Emisión: {_esc(fecha)}</div>
                </td>
            </tr>
        </table>
    </div>"""


def _paciente_html(p: Paciente, medico: Usuario | None) -> str:
    edad_str = f"{p.edad} años ({_fecha(p.fecha_nacimiento)})" if p.fecha_nacimiento else "—"
    return f"""
    <div class="paciente-box">
        <h2>{_esc(p.apellidos.upper())}, {_esc(p.nombres)}</h2>
        <table class="meta-table">
            <tr>
                <td><strong>Documento</strong>{_esc(p.tipo_documento)}: {_esc(p.cedula_identidad)}</td>
                <td><strong>N.º Expediente</strong>{_esc(p.nro_expediente)}</td>
                <td><strong>Edad / Nacimiento</strong>{edad_str}</td>
            </tr>
            <tr>
                <td><strong>Sexo / Estado Civil</strong>{_val(p.sexo)} / {_val(p.estado_civil)}</td>
                <td><strong>Grupo Sanguíneo</strong>{_val(p.grupo_sanguineo)}</td>
                <td><strong>Régimen / EPS</strong>{_val(p.regimen)} / {_val(p.eps)}</td>
            </tr>
            <tr>
                <td><strong>Teléfono</strong>{_val(p.telefono)}</td>
                <td><strong>Correo</strong>{_val(p.correo)}</td>
                <td><strong>Médico Responsable</strong>{_esc(medico.nombre_completo) if medico else '—'}</td>
            </tr>
        </table>
    </div>"""


def _footer_html(medico: Usuario | None, firmado: bool, fecha_doc: datetime | None = None) -> str:
    estado = (
        '<span class="badge badge-ok">FIRMADO DIGITALMENTE</span>'
        if firmado
        else '<span class="badge badge-warn">BORRADOR / PENDIENTE DE FIRMA</span>'
    )
    reg = f"Reg. Médico: {_esc(medico.registro_medico)}<br>" if medico and medico.registro_medico else ""
    correo = _esc(medico.correo) if medico else ""
    return f"""
    <table class="firma-box">
        <tr>
            <td>
                <div class="firma-linea">
                    <strong>{_esc(medico.nombre_completo) if medico else 'Médico tratante'}</strong><br>
                    {reg}{correo}
                </div>
            </td>
            <td>
                <div class="firma-linea">
                    <strong>Estado del Informe</strong><br>
                    {estado}<br>
                    {_fecha(fecha_doc or datetime.now(timezone.utc))}
                </div>
            </td>
        </tr>
    </table>
    <div class="footer">
        Este documento es confidencial y está protegido por la normativa vigente sobre datos clínicos.
        Su reproducción o divulgación no autorizada está prohibida.
    </div>"""


def _adjuntos_dicom_html(
    adjuntos: list[AdjuntoConsulta],
    estudios_dicom: list[EstudioDICOM],
    snapshots: list[StudySnapshot] | None = None,
) -> str:
    """Renderiza adjuntos (con SHA-256), estudios DICOM y study_snapshots (imagen + SHA-256)."""
    partes: list[str] = []
    snapshots = snapshots or []

    if adjuntos:
        filas = "".join(
            f"<tr>"
            f"<td>{_esc(a.nombre_original)}</td>"
            f"<td>{_esc(a.categoria.replace('_', ' ').title())}</td>"
            f"<td>{_val(a.descripcion)}</td>"
            f"<td style='font-family:monospace; font-size:6.8pt; color:#475569; word-break:break-all;'>{_esc(a.checksum_sha256)}</td>"
            f"<td style='text-align:right; white-space:nowrap;'>{round(a.tamano_bytes / 1024, 1)} KB</td>"
            f"</tr>"
            for a in adjuntos
        )
        partes.append(
            f'<div class="subhead">Archivos Adjuntos ({len(adjuntos)})</div>'
            f'<table class="data-table">'
            f'<thead><tr><th>Archivo</th><th>Categoría</th><th>Descripción</th><th>SHA-256 Integridad</th><th style="text-align:right">Tamaño</th></tr></thead>'
            f'<tbody>{filas}</tbody></table>'
        )
    if estudios_dicom:
        filas = "".join(
            f"<tr>"
            f"<td><strong>{_val(e.modalidad)}</strong></td>"
            f"<td>{_val(e.descripcion_estudio)}</td>"
            f"<td>{_fecha(e.fecha_estudio)}</td>"
            f"<td style='font-family:monospace; font-size:7pt; color:#475569;'>{_val(e.study_instance_uid)}</td>"
            f"<td>{_val(e.notas)}</td>"
            f"</tr>"
            for e in estudios_dicom
        )
        partes.append(
            f'<div class="subhead">Estudios DICOM Asociados ({len(estudios_dicom)})</div>'
            f'<table class="data-table">'
            f'<thead><tr><th>Modalidad</th><th>Descripción</th><th>Fecha</th><th>StudyInstanceUID</th><th>Notas</th></tr></thead>'
            f'<tbody>{filas}</tbody></table>'
        )
    if snapshots:
        bloques_snap = []
        for s in snapshots:
            img_html = ""
            if s.imagen_bin:
                b64 = base64.b64encode(s.imagen_bin).decode("ascii")
                img_html = (
                    f'<td style="width:130px; text-align:center; vertical-align:middle; padding:4px; border:none; background:transparent;">'
                    f'<img src="data:{_esc(s.mime_type)};base64,{b64}" style="max-width:120px; max-height:110px; border:1px solid #cbd5e1; border-radius:4px;"/>'
                    f'</td>'
                )
            bloques_snap.append(
                f'<div class="field-box" style="margin-bottom:6px; page-break-inside:avoid;">'
                f'<table style="width:100%; border-collapse:collapse; margin:0;"><tr>'
                f'{img_html}'
                f'<td style="vertical-align:top; border:none; background:transparent; padding:2px 6px;">'
                f'<div style="font-weight:bold; font-size:8.5pt; color:#0f766e;">{_val(s.etiqueta, "Snapshot DICOM")}</div>'
                f'<div style="font-size:7.6pt; color:#334155;">Orthanc ID: <code>{_esc(s.orthanc_study_id)}</code>'
                f'{f" &middot; UID: <code>{_esc(s.study_instance_uid)}</code>" if s.study_instance_uid else ""}</div>'
                f'<div style="font-size:7.6pt; color:#475569;">Capturado: {_fecha(s.created_at)}'
                f'{f" &middot; Notas: {_esc(s.notas)}" if s.notas else ""}</div>'
                f'<div style="font-size:6.8pt; font-family:monospace; color:#0f172a; margin-top:3px; word-break:break-all;">'
                f'<strong>SHA-256:</strong> {_esc(s.checksum_sha256)}</div>'
                f'</td></tr></table></div>'
            )
        partes.append(
            f'<div class="subhead">Study Snapshots con Hash de Integridad ({len(snapshots)})</div>'
            f'{"".join(bloques_snap)}'
        )
    if not partes:
        return ""
    return f'<section><h3>Anexos, Imagenología y Verificación de Integridad</h3>{"".join(partes)}</section>'


def _mastograma_detalle_html(mastograma_data: dict[str, Any] | None, titulo: str = "Mastograma (Hallazgos Clínicos)") -> str:
    """Renderiza Mastograma SVG inline + tabla detallada de cuadrantes y observaciones."""
    if not isinstance(mastograma_data, dict):
        return ""
    der = mastograma_data.get("mama_derecha") or {}
    izq = mastograma_data.get("mama_izquierda") or {}
    if not der and not izq:
        return ""

    svg_html = generar_svg_mastograma(mastograma_data)
    cuadrante_nombres = {
        "CSE": "Cuadrante Superior Externo",
        "CSI": "Cuadrante Superior Interno",
        "CII": "Cuadrante Inferior Interno",
        "CIE": "Cuadrante Inferior Externo",
        "retroareolar": "Región Retroareolar",
    }

    filas_hallazgos: list[str] = []
    for lat_label, mama in (("Mama Derecha", der), ("Mama Izquierda", izq)):
        cuadrantes = mama.get("cuadrantes") or {}
        for key, c_nombre in cuadrante_nombres.items():
            cdata = cuadrantes.get(key)
            if not isinstance(cdata, dict):
                continue
            hallazgos = cdata.get("hallazgos") or []
            if hallazgos:
                for h in hallazgos:
                    if not isinstance(h, dict):
                        continue
                    tam = f"{h.get('tamano_cm')} cm" if h.get("tamano_cm") else "—"
                    detalles = ", ".join(
                        p for p in [
                            h.get("consistencia"),
                            h.get("movilidad"),
                            h.get("bordes"),
                            f"Dolor: {h.get('dolor')}" if h.get("dolor") else None,
                            h.get("notas"),
                        ] if p
                    )
                    filas_hallazgos.append(
                        f"<tr><td><strong>{lat_label}</strong></td>"
                        f"<td>{c_nombre}</td>"
                        f"<td>{_val(h.get('tipo'))}</td>"
                        f"<td style='text-align:center'>{tam}</td>"
                        f"<td>{_val(detalles)}</td></tr>"
                    )
            elif cdata.get("tiene_hallazgo"):
                filas_hallazgos.append(
                    f"<tr><td><strong>{lat_label}</strong></td>"
                    f"<td>{c_nombre}</td>"
                    f"<td>Hallazgo señalado</td>"
                    f"<td style='text-align:center'>—</td><td>—</td></tr>"
                )

    tabla_cuadrantes = ""
    if filas_hallazgos:
        tabla_cuadrantes = (
            '<table class="data-table"><thead><tr>'
            '<th>Mama</th><th>Cuadrante</th><th>Hallazgo</th><th style="text-align:center">Tamaño</th><th>Características</th>'
            f'</tr></thead><tbody>{"".join(filas_hallazgos)}</tbody></table>'
        )
    else:
        tabla_cuadrantes = '<p class="muted" style="font-size:8.5pt; margin-bottom:6px;">Sin lesiones nodulares o asimetrías marcadas en los cuadrantes.</p>'

    obs_der = der.get("observacion_adicional")
    obs_izq = izq.get("observacion_adicional")
    obs_html = ""
    if obs_der or obs_izq:
        obs_html = f"""
        <table class="two-col" style="margin-top:4px;">
            <tr>
                <td><div class="field-box"><span class="field-label">Obs. Mama Derecha</span><span class="field-value pre">{_val(obs_der)}</span></div></td>
                <td><div class="field-box"><span class="field-label">Obs. Mama Izquierda</span><span class="field-value pre">{_val(obs_izq)}</span></div></td>
            </tr>
        </table>"""

    return f'<section><h3>{_esc(titulo)}</h3>{svg_html}{tabla_cuadrantes}{obs_html}</section>'


# ─────────────────────────────────────────────────────────────
# Builders de contenido por especialidad (reusados en individual y general)
# ─────────────────────────────────────────────────────────────
def _contenido_mastologia_html(
    consulta: Consulta,
    detalle: ConsultaMastologia,
    adjuntos: list[AdjuntoConsulta],
    estudios_dicom: list[EstudioDICOM],
    snapshots: list[StudySnapshot] | None = None,
) -> str:
    enf_actual = (
        f'<div class="field-box"><span class="field-label">Enfermedad Actual</span>'
        f'<span class="field-value pre">{_esc(detalle.enfermedad_actual)}</span></div>'
        if detalle.enfermedad_actual
        else ""
    )
    motivo_html = f"""
    <section>
        <h3>Motivo de Consulta y Enfermedad Actual</h3>
        <div class="field-box"><span class="field-label">Motivo de Consulta</span><span class="field-value pre">{_val(consulta.motivo_consulta)}</span></div>
        {enf_actual}
    </section>"""

    gesta_str = f"G{detalle.gesta or 0} P{detalle.para or 0} A{detalle.abortos or 0} C{detalle.cesareas or 0}"
    ant_html = f"""
    <section>
        <h3>Antecedentes Gineco-Obstétricos y Oncológicos</h3>
        <table class="three-col">
            <tr>
                <td><div class="field-box"><span class="field-label">Menarquía</span><span class="field-value">{_val(detalle.menarquia)} años</span></div></td>
                <td><div class="field-box"><span class="field-label">Fórmula Obstétrica</span><span class="field-value"><strong>{gesta_str}</strong></span></div></td>
                <td><div class="field-box"><span class="field-label">Menopausia</span><span class="field-value">{si_no(detalle.menopausia)}{f' ({detalle.edad_menopausia} años)' if detalle.edad_menopausia else ''}</span></div></td>
            </tr>
            <tr>
                <td><div class="field-box"><span class="field-label">Lactancia</span><span class="field-value">{si_no(detalle.lactancia)}{f' ({detalle.meses_lactancia} meses)' if detalle.meses_lactancia else ''}</span></div></td>
                <td><div class="field-box"><span class="field-label">Anticonceptivos</span><span class="field-value">{si_no(detalle.uso_anticonceptivos)}{f' ({_esc(detalle.tipo_anticonceptivo)})' if detalle.tipo_anticonceptivo else ''}</span></div></td>
                <td><div class="field-box"><span class="field-label">Terapia Hormonal</span><span class="field-value">{si_no(detalle.terapia_hormonal)}</span></div></td>
            </tr>
        </table>
        <table class="two-col" style="margin-top:4px;">
            <tr>
                <td><div class="field-box"><span class="field-label">Cáncer de Mama Familiar (1.º/2.º grado)</span><span class="field-value"><strong>{si_no(detalle.cancer_mama_familiar)}</strong>{f' — {_esc(detalle.parentesco_edad_cancer_mama)}' if detalle.parentesco_edad_cancer_mama else ''}</span></div></td>
                <td><div class="field-box"><span class="field-label">Cáncer Ovario / Páncreas / Próstata Familiar</span><span class="field-value"><strong>{si_no(detalle.cancer_ovario_pancreas_prostata_familiar)}</strong></span></div></td>
            </tr>
        </table>
    </section>"""

    masto_html = _mastograma_detalle_html(detalle.mastograma_data, "Mastograma Interactivo (Hallazgos Clínicos)")

    estudios_html = ""
    if detalle.eco_mamario or detalle.mamografia:
        estudios_html = f"""
        <section>
            <h3>Estudios Complementarios y Exámenes Especiales</h3>
            <table class="two-col">
                <tr>
                    <td><div class="field-box"><span class="field-label">Eco Mamario</span><span class="field-value pre">{_val(detalle.eco_mamario)}</span></div></td>
                    <td><div class="field-box"><span class="field-label">Mamografía</span><span class="field-value pre">{_val(detalle.mamografia)}</span></div></td>
                </tr>
            </table>
        </section>"""

    birads_alerta = ""
    if detalle.birads_derecha in ("4A", "4B", "4C", "5", "6") or detalle.birads_izquierda in ("4A", "4B", "4C", "5", "6"):
        birads_alerta = '<div class="alerta">Clasificación BI-RADS con indicación de biopsia — Requiere seguimiento oncológico prioritario.</div>'

    birads_html = f"""
    <section>
        <h3>Clasificación BI-RADS (ACR)</h3>
        {birads_alerta}
        <table class="two-col">
            <tr>
                <td><div class="field-box"><span class="field-label">Mama Derecha</span><span class="{_birads_clase(detalle.birads_derecha)}">BI-RADS {_val(detalle.birads_derecha)}</span></div></td>
                <td><div class="field-box"><span class="field-label">Mama Izquierda</span><span class="{_birads_clase(detalle.birads_izquierda)}">BI-RADS {_val(detalle.birads_izquierda)}</span></div></td>
            </tr>
        </table>
        {f'<div class="field-box"><span class="field-label">Justificación Clínica</span><span class="field-value pre">{_esc(detalle.justificacion_birads)}</span></div>' if detalle.justificacion_birads else ''}
        {f'<div class="field-box"><span class="field-label">Nota Adicional BI-RADS</span><span class="field-value pre">{_esc(detalle.nota_adicional_birads)}</span></div>' if detalle.nota_adicional_birads else ''}
    </section>"""

    tnm_html = ""
    if detalle.tnm_t or detalle.tnm_n or detalle.tnm_m or detalle.estadio_clinico:
        tnm_html = f"""
        <section>
            <h3>Estadificación TNM (AJCC 8va Edición)</h3>
            <table class="data-table">
                <thead><tr><th>Tumor (T)</th><th>Ganglios (N)</th><th>Metástasis (M)</th><th>Estadio Clínico</th></tr></thead>
                <tbody><tr>
                    <td><strong>{_val(detalle.tnm_t)}</strong></td>
                    <td><strong>{_val(detalle.tnm_n)}</strong></td>
                    <td><strong>{_val(detalle.tnm_m)}</strong></td>
                    <td><span class="badge badge-estadio">{_val(detalle.estadio_clinico)}</span></td>
                </tr></tbody>
            </table>
        </section>"""

    ihq_html = ""
    if isinstance(detalle.inmunohistoquimica, dict) and detalle.inmunohistoquimica:
        ihq = detalle.inmunohistoquimica
        re_d = ihq.get("receptor_estrogeno") or {}
        rp_d = ihq.get("receptor_progesterona") or {}
        her2_d = ihq.get("her2_neu") or {}
        subtipo = ihq.get("subtipo_molecular_calculado") or "Pendiente"
        ihq_html = f"""
        <section>
            <h3>Inmunohistoquímica (IHQ)</h3>
            <table class="data-table">
                <thead><tr><th>Biomarcador</th><th>Resultado</th><th>Detalle</th></tr></thead>
                <tbody>
                    <tr><td><strong>Receptor de Estrógeno (RE)</strong></td><td>{_val(re_d.get('resultado'))}</td><td>{f"{re_d.get('porcentaje')}%" if re_d.get('porcentaje') is not None else '—'}</td></tr>
                    <tr><td><strong>Receptor de Progesterona (RP)</strong></td><td>{_val(rp_d.get('resultado'))}</td><td>{f"{rp_d.get('porcentaje')}%" if rp_d.get('porcentaje') is not None else '—'}</td></tr>
                    <tr><td><strong>HER2/neu</strong></td><td>{_val(her2_d.get('resultado'))}</td><td>FISH: {_val(her2_d.get('fish'))}</td></tr>
                    <tr><td><strong>Ki-67 / Grado Histológico</strong></td><td>{f"{ihq.get('ki67')}%" if ihq.get('ki67') is not None else '—'}</td><td>Grado: {_val(ihq.get('grado_histologico'))}</td></tr>
                </tbody>
            </table>
            <div style="margin-top:4px;"><span class="badge badge-estadio">Subtipo Molecular: {_esc(subtipo)}</span></div>
        </section>"""

    plan_html = ""
    if detalle.plan_manejo or detalle.proxima_cita_dias:
        plan_html = f"""
        <section>
            <h3>Plan de Manejo y Seguimiento</h3>
            {f'<div class="conducta">{_esc(detalle.plan_manejo)}</div>' if detalle.plan_manejo else ''}
            {f'<div class="field-box"><span class="field-label">Próxima Cita</span><span class="field-value">En {detalle.proxima_cita_dias} días</span></div>' if detalle.proxima_cita_dias else ''}
        </section>"""

    informe_firmado = ""
    if consulta.informe_firmado and consulta.informe_generado:
        informe_firmado = (
            '<section><h3>Informe Médico Firmado</h3>'
            f'<div class="field-box"><span class="field-value pre">{_esc(consulta.informe_generado)}</span></div></section>'
        )

    return "".join([
        motivo_html,
        ant_html,
        masto_html,
        estudios_html,
        birads_html,
        tnm_html,
        ihq_html,
        plan_html,
        _adjuntos_dicom_html(adjuntos, estudios_dicom, snapshots),
        informe_firmado,
    ])


def _contenido_cirugia_html(
    consulta: Consulta,
    detalle: ConsultaCirugiaGeneral,
    adjuntos: list[AdjuntoConsulta],
    estudios_dicom: list[EstudioDICOM],
    snapshots: list[StudySnapshot] | None = None,
) -> str:
    motivo_html = f"""
    <section>
        <h3>Motivo de Consulta y Enfermedad Actual</h3>
        <div class="field-box"><span class="field-label">Motivo de Consulta</span><span class="field-value pre">{_val(consulta.motivo_consulta)}</span></div>
        {f'<div class="field-box"><span class="field-label">Enfermedad Actual</span><span class="field-value pre">{_esc(detalle.enfermedad_actual)}</span></div>' if detalle.enfermedad_actual else ''}
    </section>"""

    ant_html = ""
    if isinstance(detalle.antecedentes, dict) and detalle.antecedentes:
        ant = detalle.antecedentes
        pat = ant.get("patologicos") or {}
        enf = pat.get("enfermedades") or {}
        enf_lista = [
            lbl for key, lbl in (
                ("hta", "HTA"),
                ("dm", "DM"),
                ("cardiopatias", "Cardiopatías"),
                ("asma_epoc", "Asma/EPOC"),
                ("enfermedad_renal", "Enfermedad Renal"),
            ) if enf.get(key)
        ]
        if enf.get("otras"):
            enf_lista.append(f"Otras: {enf.get('otras')}")
        enf_str = ", ".join(enf_lista) if enf_lista else "Ninguna documentada"
        alergias = pat.get("alergias") or {}
        alergias_str = f"Medicamentosas: {alergias.get('medicamentosas') or 'Ninguna'} | Otras: {alergias.get('otras') or 'Ninguna'}"
        transf = pat.get("transfusionales") or {}
        transf_str = si_no(transf.get("realizadas")) + (f" (Reacciones: {transf.get('reacciones')})" if transf.get("reacciones") else "")
        nopat = ant.get("no_patologicos") or {}
        tab = nopat.get("tabaco") or {}
        alc = nopat.get("alcohol") or {}
        drog = nopat.get("drogas") or {}
        fam = ant.get("familiares") or {}

        ant_html = f"""
        <section>
            <h3>Antecedentes del Paciente</h3>
            <table class="table-compact">
                <tr><td class="td-label">Enfermedades Sistémicas</td><td>{_esc(enf_str)}</td></tr>
                <tr><td class="td-label">Cirugías Previas</td><td>{_val(pat.get('cirugias_previas'), 'Ninguna')}</td></tr>
                <tr><td class="td-label">Alergias</td><td>{_esc(alergias_str)}</td></tr>
                <tr><td class="td-label">Transfusionales</td><td>{_esc(transf_str)}</td></tr>
                <tr><td class="td-label">Medicación Actual</td><td>{_val(pat.get('medicacion_actual'), 'Ninguna')}</td></tr>
                <tr><td class="td-label">Hábitos Psicobiológicos</td><td>
                    Tabaco: {si_no(tab.get('consume'))}{f" ({_esc(tab.get('frecuencia_anos'))})" if tab.get('frecuencia_anos') else ''} &middot;
                    Alcohol: {si_no(alc.get('consume'))}{f" ({_esc(alc.get('frecuencia'))})" if alc.get('frecuencia') else ''} &middot;
                    Drogas: {si_no(drog.get('consume'))}{f" ({_esc(drog.get('especificar'))})" if drog.get('especificar') else ''}
                </td></tr>
                <tr><td class="td-label">Familiares</td><td>
                    CV/HTA: {_val(fam.get('cardiovasculares_hta'))} &middot;
                    DM: {_val(fam.get('diabetes_endocrinopatias'))} &middot;
                    Oncológicos: {_val(fam.get('oncologicos'))} &middot;
                    Otros: {_val(fam.get('otros'))}
                </td></tr>
            </table>
        </section>"""

    imc_str = f"{detalle.imc} kg/m²" if detalle.imc else "—"
    sv_html = f"""
    <section>
        <h3>Signos Vitales y Antropometría</h3>
        <table class="data-table">
            <thead><tr><th>PA</th><th>FC</th><th>FR</th><th>Temp.</th><th>SatO₂</th><th>Peso / Talla (IMC)</th></tr></thead>
            <tbody><tr>
                <td>{_val(detalle.presion_arterial)}</td>
                <td>{f'{detalle.frecuencia_cardiaca} lpm' if detalle.frecuencia_cardiaca else '—'}</td>
                <td>{f'{detalle.frecuencia_respiratoria} rpm' if detalle.frecuencia_respiratoria else '—'}</td>
                <td>{f'{detalle.temperatura} °C' if detalle.temperatura else '—'}</td>
                <td>{f'{detalle.saturacion_o2}%' if detalle.saturacion_o2 else '—'}</td>
                <td>{_val(detalle.peso_kg)} kg / {_val(detalle.talla_cm)} cm (<strong>{imc_str}</strong>)</td>
            </tr></tbody>
        </table>
    </section>"""

    asa_alerta = ""
    if detalle.asa in ("ASA IV", "ASA V"):
        asa_alerta = '<div class="alerta">Paciente de ALTO RIESGO anestésico — Evaluación anestesiológica preoperatoria OBLIGATORIA.</div>'

    charlson_block = ""
    if detalle.charlson_score is not None:
        comorb = ", ".join(c.replace("_", " ").title() for c in (detalle.charlson_comorbilidades or [])) or "Ninguna"
        charlson_block = (
            f'<div class="field-box" style="margin-top:6px;">'
            f'<span class="field-label">Índice de Charlson</span>'
            f'<span class="field-value"><strong>Score: {detalle.charlson_score}</strong> &middot; '
            f'Mortalidad 10 años: <strong>{_val(detalle.charlson_mortalidad_10a)}</strong> &middot; '
            f'Comorbilidades: {_esc(comorb)}</span></div>'
        )

    riesgo_html = f"""
    <section>
        <h3>Riesgo Quirúrgico (ASA / Charlson)</h3>
        {asa_alerta}
        <div class="field-box">
            <span class="field-label">Clasificación ASA</span>
            <span class="{_asa_clase(detalle.asa)}">{_val(detalle.asa)}</span>
            {f'<div style="margin-top:4px;" class="pre">{_esc(detalle.justificacion_asa)}</div>' if detalle.justificacion_asa else ''}
        </div>
        {charlson_block}
    </section>"""

    ea_html = ""
    if isinstance(detalle.examen_abdominal, dict) and detalle.examen_abdominal:
        ea = detalle.examen_abdominal
        signos = ea.get("signos_peritoneales") or {}
        signos_pos = [k.title() for k, v in signos.items() if v]
        cuadrantes = ea.get("cuadrantes_dolorosos") or []
        megalias = [
            lbl for cond, lbl in (
                ((ea.get("megalias") or {}).get("hepatomegalia"), "Hepatomegalia"),
                ((ea.get("megalias") or {}).get("esplenomegalia"), "Esplenomegalia"),
                (ea.get("ascitis"), "Ascitis"),
            ) if cond
        ]
        ea_html = f"""
        <section>
            <h3>Examen Físico Abdominal</h3>
            <table class="table-compact">
                <tr><td class="td-label">Inspección</td><td>{_val(ea.get('inspeccion'))}</td></tr>
                <tr><td class="td-label">Ruidos Hidroaéreos</td><td>{_val(ea.get('ruidos_hidroaereos'))}</td></tr>
                <tr><td class="td-label">Palpación Superficial</td><td>{_val(ea.get('palpacion_superficial'))}</td></tr>
                <tr><td class="td-label">Palpación Profunda</td><td>{_val(ea.get('palpacion_profunda'))}</td></tr>
                <tr><td class="td-label">Cuadrantes Dolorosos</td><td>{_esc(', '.join(cuadrantes)) if cuadrantes else 'Ninguno'}</td></tr>
                <tr><td class="td-label">Signos Peritoneales (+)</td><td><strong>{_esc(', '.join(signos_pos)) if signos_pos else 'Ninguno'}</strong></td></tr>
                <tr><td class="td-label">Megalias / Ascitis</td><td>{_esc(', '.join(megalias)) if megalias else 'Ninguna'}</td></tr>
            </table>
        </section>"""

    ec_html = ""
    if isinstance(detalle.estudios_complementarios, dict) and detalle.estudios_complementarios:
        ec = detalle.estudios_complementarios
        ec_html = f"""
        <section>
            <h3>Estudios Complementarios y Exámenes Especiales</h3>
            {f'<div class="field-box"><span class="field-label">1. Imagenología</span><span class="field-value pre">{_esc(ec.get("estudios_imagenologia"))}</span></div>' if ec.get('estudios_imagenologia') else ''}
            {f'<div class="field-box"><span class="field-label">2. Revisión Directa de Imágenes</span><span class="field-value pre">{_esc(ec.get("hallazgos_imagen_directa"))}</span></div>' if ec.get('hallazgos_imagen_directa') else ''}
            {f'<div class="field-box"><span class="field-label">3. Pruebas Especiales / Lab / Biopsias</span><span class="field-value pre">{_esc(ec.get("pruebas_examenes_especiales"))}</span></div>' if ec.get('pruebas_examenes_especiales') else ''}
        </section>"""

    proc_html = ""
    if detalle.procedimiento_planeado or detalle.tecnica_anestesia or detalle.consentimiento_firmado:
        proc_html = f"""
        <section>
            <h3>Procedimiento Quirúrgico Planeado</h3>
            <table class="data-table">
                <thead><tr><th>Procedimiento</th><th>Técnica Anestésica</th><th>Tiempo Estimado</th><th>Consentimiento</th></tr></thead>
                <tbody><tr>
                    <td>{_val(detalle.procedimiento_planeado)}</td>
                    <td>{_val(detalle.tecnica_anestesia)}</td>
                    <td>{f'{detalle.tiempo_quirurgico_min} min' if detalle.tiempo_quirurgico_min else '—'}</td>
                    <td><span class="badge {'badge-ok' if detalle.consentimiento_firmado else 'badge-warn'}">{'Firmado' if detalle.consentimiento_firmado else 'Pendiente'}</span></td>
                </tr></tbody>
            </table>
        </section>"""

    dx_html = ""
    if detalle.diagnosticos:
        filas = "".join(
            f"<tr><td>{'Principal' if d.get('principal') or i == 0 else 'Secundario'}</td>"
            f"<td><strong>{_esc(d.get('codigo', ''))}</strong></td><td>{_esc(d.get('descripcion', ''))}</td></tr>"
            for i, d in enumerate(detalle.diagnosticos)
        )
        dx_html = f'<section><h3>Diagnósticos CIE-10</h3><table class="data-table"><thead><tr><th style="width:18%">Tipo</th><th style="width:18%">Código</th><th>Descripción</th></tr></thead><tbody>{filas}</tbody></table></section>'

    plan_html = ""
    if detalle.plan_manejo or detalle.proxima_cita_dias or detalle.informacion_adicional:
        plan_html = f"""
        <section>
            <h3>Plan de Manejo y Notas Adicionales</h3>
            {f'<div class="conducta">{_esc(detalle.plan_manejo)}</div>' if detalle.plan_manejo else ''}
            {f'<div class="field-box"><span class="field-label">Información Adicional</span><span class="field-value pre">{_esc(detalle.informacion_adicional)}</span></div>' if detalle.informacion_adicional else ''}
            {f'<div class="field-box"><span class="field-label">Próxima Cita</span><span class="field-value">En {detalle.proxima_cita_dias} días</span></div>' if detalle.proxima_cita_dias else ''}
        </section>"""

    informe_firmado = ""
    if consulta.informe_firmado and consulta.informe_generado:
        informe_firmado = (
            '<section><h3>Informe Operatorio Firmado</h3>'
            f'<div class="field-box"><span class="field-value pre">{_esc(consulta.informe_generado)}</span></div></section>'
        )

    return "".join([
        motivo_html,
        ant_html,
        sv_html,
        riesgo_html,
        ea_html,
        ec_html,
        proc_html,
        dx_html,
        plan_html,
        _adjuntos_dicom_html(adjuntos, estudios_dicom, snapshots),
        informe_firmado,
    ])


def _contenido_ginecologia_html(
    consulta: Consulta,
    detalle: ConsultaGinecologiaObstetricia,
    adjuntos: list[AdjuntoConsulta],
    estudios_dicom: list[EstudioDICOM],
    snapshots: list[StudySnapshot] | None = None,
) -> str:
    motivo_html = f"""
    <section>
        <h3>Motivo de Consulta y Enfermedad Actual</h3>
        <div class="field-box"><span class="field-label">Motivo de Consulta</span><span class="field-value pre">{_val(consulta.motivo_consulta)}</span></div>
        {f'<div class="field-box"><span class="field-label">Enfermedad Actual</span><span class="field-value pre">{_esc(detalle.enfermedad_actual)}</span></div>' if detalle.enfermedad_actual else ''}
    </section>"""

    ap = detalle.antecedentes_personales or {}
    alergias_data = ap.get("alergias") or {}
    if alergias_data.get("niega"):
        alergias_txt = "Niega alergias medicamentosas y a látex"
    elif alergias_data.get("detalle"):
        alergias_txt = f"ALERGIAS: {alergias_data.get('detalle')}"
    else:
        alergias_txt = "No registradas"

    pref_abordaje = detalle.preferencia_abordaje_quirurgico or ap.get("preferencia_abordaje_quirurgico") or "No especificado"
    ant_pers_html = f"""
    <section>
        <h3>1. Antecedentes Personales, Quirúrgicos e Informática Médica</h3>
        <table class="table-compact">
            <tr><td class="td-label">Patologías Crónicas</td><td>{_val(ap.get('patologias_cronicas_relevantes'), 'No refiere')}</td></tr>
            <tr><td class="td-label">Alergias (Fármacos / Látex)</td><td><strong>{_esc(alergias_txt)}</strong></td></tr>
            <tr><td class="td-label">Quirúrgicos Pélvicos/Abdominales</td><td>{_val(ap.get('quirurgicos_pelvicos_abdominales'), 'No refiere')}</td></tr>
            <tr><td class="td-label">Riesgo Adherencial Estimado</td><td><strong>{_val(ap.get('riesgo_adherencial_estimado'), 'No estimado')}</strong></td></tr>
            <tr><td class="td-label">Preferencia Abordaje Quirúrgico</td><td><strong>{_esc(pref_abordaje)}</strong> (Evidencia SEGO 2026)</td></tr>
            <tr><td class="td-label">Procedimientos Previos</td><td>{_val(ap.get('procedimientos_previos'), 'No refiere')}</td></tr>
            <tr><td class="td-label">Interoperabilidad</td><td style="color:#0369a1;">Compatible con estándares HL7/FHIR R4 (AllergyIntolerance, Condition, Procedure)</td></tr>
        </table>
    </section>"""

    fo_str = f"G{detalle.gesta or 0} P{detalle.para or 0} A{detalle.abortos or 0} C{detalle.cesareas or 0} HV{detalle.hijos_vivos or 0}"
    vph_str = f"Sí ({detalle.dosis_vph or '—'} dosis)" if detalle.vacunacion_vph else ("No" if detalle.vacunacion_vph is False else "—")
    eg_html = ""
    if detalle.fum:
        try:
            ref_date = consulta.fecha_consulta.date() if isinstance(consulta.fecha_consulta, datetime) else date.today()
            eg = calcular_edad_gestacional(detalle.fum, ref_date)
            eg_html = (
                f'<div class="field-box" style="margin-top:4px;"><span class="field-label">Cálculo Obstétrico (Regla de Naegele)</span>'
                f'<span class="field-value">Edad Gestacional: <strong>{eg.semanas} sem + {eg.dias} días</strong> (Trimestre {eg.trimestre}) &middot; '
                f'FPP: <strong>{_fecha(eg.fecha_probable_parto)}</strong></span></div>'
            )
        except ValueError:
            pass

    ant_go_html = f"""
    <section>
        <h3>2. Antecedentes Gineco-Obstétricos</h3>
        <table class="grid-table">
            <thead><tr><th>Fórmula Obstétrica</th><th>Menarquía</th><th>Ciclos</th><th>FUM</th><th>Anticoncepción</th><th>Vacuna VPH</th></tr></thead>
            <tbody><tr>
                <td><strong>{fo_str}</strong></td>
                <td>{f'{detalle.menarquia} años' if detalle.menarquia else '—'}</td>
                <td>{_val(detalle.ciclos_menstruales)}</td>
                <td>{_fecha(detalle.fum)}</td>
                <td>{_val(detalle.metodo_anticonceptivo)}</td>
                <td>{vph_str}</td>
            </tr></tbody>
        </table>
        {eg_html}
        {f'<div class="field-box" style="margin-top:4px;"><span class="field-label">Citología / HPV</span><span class="field-value">{_esc(detalle.citologia_vph_hallazgo)}</span></div>' if detalle.citologia_vph_hallazgo else ''}
    </section>"""

    imc_str = f"{detalle.imc} kg/m²" if detalle.imc else "—"
    orads_alerta = ""
    if detalle.orads_mr_score in ("4", "5"):
        orads_alerta = '<div class="alerta">Clasificación O-RADS de alto riesgo — Derivación prioritaria a Ginecología Oncológica.</div>'
    vitales_html = f"""
    <section>
        <h3>3. Signos Vitales y Evaluación O-RADS / FIGO</h3>
        {orads_alerta}
        <table class="grid-table">
            <thead><tr><th>Presión Arterial</th><th>FC</th><th>Peso / Talla</th><th>IMC</th><th>O-RADS MR</th><th>FIGO Miometrial</th></tr></thead>
            <tbody><tr>
                <td>{f'{detalle.pa_sistolica}/{detalle.pa_diastolica} mmHg' if detalle.pa_sistolica else '—'}</td>
                <td>{f'{detalle.frecuencia_cardiaca} lpm' if detalle.frecuencia_cardiaca else '—'}</td>
                <td>{_val(detalle.peso_kg)} kg / {_val(detalle.talla_cm)} cm</td>
                <td><strong>{imc_str}</strong></td>
                <td style="color:#c2410c; font-weight:bold;">{_val(detalle.orads_mr_score)}</td>
                <td>{_val(detalle.figo_invasion_miometrial)}{' (Inv. estromal +)' if detalle.figo_invasion_estromal_cervical else ''}</td>
            </tr></tbody>
        </table>
    </section>"""

    ep = detalle.examen_pelvico or {}
    ep_hallazgos = ep.get("hallazgos", []) if isinstance(ep, dict) else (ep if isinstance(ep, list) else [])
    ep_html = ""
    if ep_hallazgos:
        zonas_map = {
            "uterino": "Cuerpo y Fondo Uterino",
            "endometrio": "Cavidad Endometrial",
            "anexo_der": "Anexo Derecho",
            "anexo_izq": "Anexo Izquierdo",
            "fondo_saco": "Fondo de Saco Douglas",
            "cervix": "Cuello Uterino (Cérvix)",
            "vagina": "Canal Vaginal",
            "genitales_ext": "Genitales Externos / Vulva",
        }
        filas = "".join(
            f"<tr><td><strong>{_esc(zonas_map.get(h.get('localizacion', ''), h.get('localizacion', '—')))}</strong></td>"
            f"<td>{_val(h.get('tipo'))}</td>"
            f"<td style='text-align:center'>{str(h.get('tamano_mm')) + ' mm' if h.get('tamano_mm') else '—'}</td>"
            f"<td style='text-align:center'>{_val(h.get('severidad'))}</td>"
            f"<td>{_val(h.get('descripcion'))}</td></tr>"
            for h in ep_hallazgos
            if isinstance(h, dict)
        )
        ep_html = (
            '<section><h3>4. Examen Pélvico e Inspección Ginecológica</h3>'
            f'{generar_svg_pelvis(ep)}'
            '<table class="grid-table"><thead><tr>'
            '<th style="width:24%">Región</th><th style="width:20%">Hallazgo</th>'
            '<th style="width:11%; text-align:center">Tamaño</th><th style="width:11%; text-align:center">Severidad</th>'
            '<th>Descripción Clínica</th></tr></thead>'
            f'<tbody>{filas}</tbody></table></section>'
        )

    masto_html = _mastograma_detalle_html(detalle.examen_mamario, "5. Examen Físico Mamario (Mastograma)")

    ec = detalle.estudios_complementarios or {}
    estudios_html = ""
    if isinstance(ec, dict) and (ec.get("modalidades") or ec.get("descripcion_hallazgos") or ec.get("fecha_estudios")):
        mods = ", ".join(ec.get("modalidades") or []) or "No especificadas"
        fecha_est = ec.get("fecha_estudios") or ""
        desc = ec.get("descripcion_hallazgos") or ""
        estudios_html = f"""
        <section>
            <h3>6. Estudios Complementarios y Exámenes Especiales</h3>
            <div class="field-box">
                <span class="field-label">Modalidades Evaluadas</span>
                <span class="field-value"><strong>{_esc(mods)}</strong>{f' &middot; Fecha: {_esc(fecha_est)}' if fecha_est else ''}</span>
            </div>
            {f'<div class="field-box"><span class="field-label">Descripción de los Hallazgos</span><span class="field-value pre">{_esc(desc)}</span></div>' if desc else ''}
        </section>"""

    dx_html = ""
    if detalle.diagnosticos:
        filas = "".join(
            f"<tr><td><strong>{_esc(d.get('codigo', ''))}</strong></td><td>{_esc(d.get('descripcion', ''))}</td>"
            f"<td>{'Principal' if d.get('principal') or i == 0 else 'Secundario'}</td></tr>"
            for i, d in enumerate(detalle.diagnosticos)
        )
        dx_html = f'<section><h3>Diagnósticos Clínicos (CIE-10)</h3><table class="grid-table"><thead><tr><th style="width:18%">Código</th><th>Descripción</th><th style="width:18%">Tipo</th></tr></thead><tbody>{filas}</tbody></table></section>'

    plan_html = f"""
    <section>
        <h3>Plan de Manejo y Conducta Terapéutica</h3>
        <div class="conducta">{_val(detalle.plan_manejo, 'Sin plan registrado')}</div>
        {f'<div class="field-box"><span class="field-label">Próxima Cita</span><span class="field-value">En {detalle.proxima_cita_dias} días</span></div>' if detalle.proxima_cita_dias else ''}
    </section>"""

    informe_firmado = ""
    if consulta.informe_firmado and consulta.informe_generado:
        informe_firmado = (
            '<section><h3>Informe Médico Firmado</h3>'
            f'<div class="field-box"><span class="field-value pre">{_esc(consulta.informe_generado)}</span></div></section>'
        )

    return "".join([
        motivo_html,
        ant_pers_html,
        ant_go_html,
        vitales_html,
        ep_html,
        masto_html,
        estudios_html,
        dx_html,
        plan_html,
        _adjuntos_dicom_html(adjuntos, estudios_dicom, snapshots),
        informe_firmado,
    ])


async def _cargar_anexos(
    db: AsyncSession, id_consulta: uuid.UUID
) -> tuple[list[AdjuntoConsulta], list[EstudioDICOM], list[StudySnapshot]]:
    r_adj = await db.execute(
        select(AdjuntoConsulta)
        .where(AdjuntoConsulta.id_consulta == id_consulta, AdjuntoConsulta.activo == True)
        .order_by(AdjuntoConsulta.created_at.desc())
    )
    r_dic = await db.execute(
        select(EstudioDICOM)
        .where(EstudioDICOM.id_consulta == id_consulta)
        .order_by(EstudioDICOM.created_at.desc())
    )
    r_snap = await db.execute(
        select(StudySnapshot)
        .where(StudySnapshot.id_consulta == id_consulta, StudySnapshot.activo == True)
        .order_by(StudySnapshot.created_at.desc())
    )
    return list(r_adj.scalars().all()), list(r_dic.scalars().all()), list(r_snap.scalars().all())


def _streaming_pdf(pdf_bytes: bytes, media_type: str, nombre_archivo: str) -> StreamingResponse:
    return StreamingResponse(
        io.BytesIO(pdf_bytes),
        media_type=media_type,
        headers={"Content-Disposition": f'attachment; filename="{nombre_archivo}"'},
    )


# ─────────────────────────────────────────────────────────────
# GET /reportes/mastologia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get("/mastologia/{id_consulta}", summary="Generar informe PDF de Mastología", response_class=StreamingResponse)
async def generar_reporte_mastologia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    r = await db.execute(select(Consulta).where(Consulta.id == id_consulta, Consulta.especialidad == "Mastología", Consulta.activa == True))
    consulta = r.scalar_one_or_none()
    if not consulta:
        raise HTTPException(status_code=404, detail="Consulta de Mastología no encontrada.")

    detalle = (await db.execute(select(ConsultaMastologia).where(ConsultaMastologia.id_consulta == id_consulta))).scalar_one_or_none()
    if not detalle:
        raise HTTPException(status_code=404, detail="Detalle de Mastología no encontrado.")

    paciente = (await db.execute(select(Paciente).where(Paciente.id == consulta.id_paciente))).scalar_one_or_none()
    medico = (await db.execute(select(Usuario).where(Usuario.id == consulta.id_medico))).scalar_one_or_none()
    adjuntos, dicom, snapshots = await _cargar_anexos(db, id_consulta)

    await registrar_evento(
        db=db, accion=AccionAudit.INFORME_GENERADO, recurso="informe", usuario=usuario,
        id_recurso=str(id_consulta), request=request,
        metadatos={"tipo": "PDF", "especialidad": "mastologia", "paciente_id": str(consulta.id_paciente)},
    )
    await db.commit()

    nro_informe = f"INF-MAST-{str(id_consulta)[:8].upper()}"
    cuerpo = _contenido_mastologia_html(consulta, detalle, adjuntos, dicom, snapshots)
    doc = (
        f'<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">'
        f'<title>Informe Mastología — {nro_informe}</title><style>{CSS_INFORME}</style></head><body>'
        f'{_header_html("Informe de Consulta", f"Mastología — {consulta.tipo_consulta}", nro_informe, _fecha(consulta.fecha_consulta))}'
        f'{_paciente_html(paciente, medico) if paciente else ""}'
        f'{cuerpo}'
        f'{_footer_html(medico, consulta.informe_firmado, consulta.fecha_consulta)}'
        '</body></html>'
    )
    pdf_bytes, media = _generar_pdf_bytes(doc)
    logger.info(f"✅ PDF Mastología generado: {nro_informe} ({len(pdf_bytes)} bytes, {media})")
    return _streaming_pdf(pdf_bytes, media, f"informe_mastologia_{str(id_consulta)[:8]}.pdf")


# ─────────────────────────────────────────────────────────────
# GET /reportes/cirugia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get("/cirugia/{id_consulta}", summary="Generar informe PDF de Cirugía General", response_class=StreamingResponse)
async def generar_reporte_cirugia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    r = await db.execute(select(Consulta).where(Consulta.id == id_consulta, Consulta.especialidad == "Cirugía General", Consulta.activa == True))
    consulta = r.scalar_one_or_none()
    if not consulta:
        raise HTTPException(status_code=404, detail="Consulta de Cirugía General no encontrada.")

    detalle = (await db.execute(select(ConsultaCirugiaGeneral).where(ConsultaCirugiaGeneral.id_consulta == id_consulta))).scalar_one_or_none()
    if not detalle:
        raise HTTPException(status_code=404, detail="No hay datos de Cirugía General para esta consulta.")

    paciente = (await db.execute(select(Paciente).where(Paciente.id == consulta.id_paciente))).scalar_one_or_none()
    medico = (await db.execute(select(Usuario).where(Usuario.id == consulta.id_medico))).scalar_one_or_none()
    adjuntos, dicom, snapshots = await _cargar_anexos(db, id_consulta)

    await registrar_evento(
        db=db, accion=AccionAudit.INFORME_GENERADO, recurso="informe", usuario=usuario,
        id_recurso=str(id_consulta), request=request,
        metadatos={"tipo": "PDF", "especialidad": "cirugia", "paciente_id": str(consulta.id_paciente)},
    )
    await db.commit()

    nro_informe = f"INF-CIR-{str(id_consulta)[:8].upper()}"
    cuerpo = _contenido_cirugia_html(consulta, detalle, adjuntos, dicom, snapshots)
    doc = (
        f'<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">'
        f'<title>Informe Cirugía — {nro_informe}</title><style>{CSS_INFORME}</style></head><body>'
        f'{_header_html("Evaluación Quirúrgica", f"Cirugía General — {consulta.tipo_consulta}", nro_informe, _fecha(consulta.fecha_consulta))}'
        f'{_paciente_html(paciente, medico) if paciente else ""}'
        f'{cuerpo}'
        f'{_footer_html(medico, consulta.informe_firmado, consulta.fecha_consulta)}'
        '</body></html>'
    )
    pdf_bytes, media = _generar_pdf_bytes(doc)
    logger.info(f"✅ PDF Cirugía generado: {nro_informe} ({len(pdf_bytes)} bytes, {media})")
    return _streaming_pdf(pdf_bytes, media, f"informe_cirugia_{str(id_consulta)[:8]}.pdf")


# ─────────────────────────────────────────────────────────────
# GET /reportes/ginecologia/{id_consulta}
# ─────────────────────────────────────────────────────────────
@router.get("/ginecologia/{id_consulta}", summary="Generar informe PDF de Ginecología y Obstetricia", response_class=StreamingResponse)
async def generar_reporte_ginecologia(
    id_consulta: uuid.UUID,
    request: Request,
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    r = await db.execute(select(Consulta).where(Consulta.id == id_consulta, Consulta.especialidad == "Ginecología y Obstetricia", Consulta.activa == True))
    consulta = r.scalar_one_or_none()
    if not consulta:
        raise HTTPException(status_code=404, detail="Consulta de Ginecología y Obstetricia no encontrada.")

    detalle = (await db.execute(select(ConsultaGinecologiaObstetricia).where(ConsultaGinecologiaObstetricia.id_consulta == id_consulta))).scalar_one_or_none()
    if not detalle:
        raise HTTPException(status_code=404, detail="No hay datos ginecológicos para esta consulta.")

    paciente = (await db.execute(select(Paciente).where(Paciente.id == consulta.id_paciente))).scalar_one_or_none()
    medico = (await db.execute(select(Usuario).where(Usuario.id == consulta.id_medico))).scalar_one_or_none()
    adjuntos, dicom, snapshots = await _cargar_anexos(db, id_consulta)

    await registrar_evento(
        db=db, accion=AccionAudit.INFORME_GENERADO, recurso="informe", usuario=usuario,
        id_recurso=str(id_consulta), request=request,
        metadatos={"tipo": "PDF", "especialidad": "ginecologia", "paciente_id": str(consulta.id_paciente)},
    )
    await db.commit()

    nro_informe = f"INF-GIN-{str(id_consulta)[:8].upper()}"
    cuerpo = _contenido_ginecologia_html(consulta, detalle, adjuntos, dicom, snapshots)
    doc = (
        f'<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">'
        f'<title>Informe Ginecología — {nro_informe}</title><style>{CSS_INFORME}</style></head><body>'
        f'{_header_html("Informe Gineco-Obstétrico", f"Ginecología y Obstetricia — {consulta.tipo_consulta}", nro_informe, _fecha(consulta.fecha_consulta))}'
        f'{_paciente_html(paciente, medico) if paciente else ""}'
        f'{cuerpo}'
        f'{_footer_html(medico, consulta.informe_firmado, consulta.fecha_consulta)}'
        '</body></html>'
    )
    pdf_bytes, media = _generar_pdf_bytes(doc)
    logger.info(f"✅ PDF Ginecología generado: {nro_informe} ({len(pdf_bytes)} bytes, {media})")
    return _streaming_pdf(pdf_bytes, media, f"informe_ginecologia_{str(id_consulta)[:8]}.pdf")


# ─────────────────────────────────────────────────────────────
# GET /reportes/paciente/{id_paciente}
# Expediente Cronológico Completo con Filtros (Propuesta 1 + 3)
# ─────────────────────────────────────────────────────────────
_ALIAS_ESPECIALIDAD = {
    "mastologia": "Mastología",
    "mastología": "Mastología",
    "cirugia": "Cirugía General",
    "cirugía": "Cirugía General",
    "cirugia general": "Cirugía General",
    "cirugía general": "Cirugía General",
    "ginecologia": "Ginecología y Obstetricia",
    "ginecología": "Ginecología y Obstetricia",
    "ginecologia y obstetricia": "Ginecología y Obstetricia",
    "ginecología y obstetricia": "Ginecología y Obstetricia",
}


@router.get(
    "/paciente/{id_paciente}",
    summary="Generar Expediente Clínico Cronológico Completo en PDF (más reciente → más antigua)",
    response_class=StreamingResponse,
)
async def generar_resumen_paciente(
    id_paciente: uuid.UUID,
    request: Request,
    especialidad: Optional[str] = Query(None, description="Filtrar por especialidad"),
    desde: Optional[date] = Query(None, description="Fecha inicial inclusive (YYYY-MM-DD)"),
    hasta: Optional[date] = Query(None, description="Fecha final inclusive (YYYY-MM-DD)"),
    incluir_borradores: bool = Query(True, description="Incluir consultas no firmadas"),
    db: AsyncSession = Depends(get_db),
    usuario=Depends(get_current_user_from_request),
):
    paciente = (await db.execute(select(Paciente).where(Paciente.id == id_paciente))).scalar_one_or_none()
    if not paciente:
        raise HTTPException(status_code=404, detail="Paciente no encontrado.")

    medico_solicitante = (await db.execute(select(Usuario).where(Usuario.id == usuario.id))).scalar_one_or_none()

    stmt = select(Consulta).where(Consulta.id_paciente == id_paciente, Consulta.activa == True)
    esp_normalizada: Optional[str] = None
    if especialidad:
        esp_normalizada = _ALIAS_ESPECIALIDAD.get(especialidad.strip().lower(), especialidad.strip())
        stmt = stmt.where(Consulta.especialidad == esp_normalizada)
    if desde:
        stmt = stmt.where(Consulta.fecha_consulta >= datetime.combine(desde, time.min, tzinfo=timezone.utc))
    if hasta:
        stmt = stmt.where(Consulta.fecha_consulta <= datetime.combine(hasta, time.max, tzinfo=timezone.utc))
    if not incluir_borradores:
        stmt = stmt.where(Consulta.informe_firmado == True)

    stmt = stmt.order_by(Consulta.fecha_consulta.desc())
    consultas = list((await db.execute(stmt)).scalars().all())

    await registrar_evento(
        db=db,
        accion=AccionAudit.INFORME_GENERADO,
        recurso="informe",
        usuario=usuario,
        id_recurso=str(id_paciente),
        request=request,
        metadatos={
            "tipo": "PDF expediente cronologico completo",
            "total_consultas": len(consultas),
            "especialidad": esp_normalizada,
            "desde": str(desde) if desde else None,
            "hasta": str(hasta) if hasta else None,
            "incluir_borradores": incluir_borradores,
        },
    )
    await db.commit()

    # Contadores resumen
    cnt_mast = sum(1 for c in consultas if c.especialidad == "Mastología")
    cnt_cir = sum(1 for c in consultas if c.especialidad == "Cirugía General")
    cnt_gin = sum(1 for c in consultas if c.especialidad == "Ginecología y Obstetricia")
    cnt_firm = sum(1 for c in consultas if c.informe_firmado)

    filtros_txt = []
    if esp_normalizada:
        filtros_txt.append(f"Especialidad: {esp_normalizada}")
    if desde:
        filtros_txt.append(f"Desde: {_fecha(desde)}")
    if hasta:
        filtros_txt.append(f"Hasta: {_fecha(hasta)}")
    if not incluir_borradores:
        filtros_txt.append("Solo informes firmados")
    filtros_html = (
        f'<div class="field-box" style="margin-bottom:10px;"><span class="field-label">Filtros Aplicados</span>'
        f'<span class="field-value">{_esc(" | ".join(filtros_txt))}</span></div>'
        if filtros_txt
        else ""
    )

    kpis_html = f"""
    <table class="kpi-table">
        <tr>
            <td class="kpi-cell"><div class="kpi-val">{len(consultas)}</div><div class="kpi-lbl">Total Consultas</div></td>
            <td class="kpi-cell"><div class="kpi-val" style="color:#6d28d9;">{cnt_mast}</div><div class="kpi-lbl">Mastología</div></td>
            <td class="kpi-cell"><div class="kpi-val" style="color:#be185d;">{cnt_cir}</div><div class="kpi-lbl">Cirugía General</div></td>
            <td class="kpi-cell"><div class="kpi-val" style="color:#c2410c;">{cnt_gin}</div><div class="kpi-lbl">Ginecología ({cnt_firm} firmadas)</div></td>
        </tr>
    </table>"""

    # Índice cronológico
    if not consultas:
        indice_html = '<p class="muted">No hay consultas registradas para los criterios seleccionados.</p>'
        detalles_html = ""
    else:
        filas_idx = "".join(
            f"<tr>"
            f"<td>{idx + 1}</td>"
            f"<td>{_fecha(c.fecha_consulta)}</td>"
            f"<td><strong>{_esc(c.especialidad)}</strong></td>"
            f"<td>{_esc(c.tipo_consulta)}</td>"
            f"<td>{'Firmado' if c.informe_firmado else 'Borrador'}</td>"
            f"</tr>"
            for idx, c in enumerate(consultas)
        )
        indice_html = (
            '<section><h3>Índice Cronológico (Más reciente → Más antigua)</h3>'
            '<table class="data-table"><thead><tr>'
            '<th style="width:6%">#</th><th style="width:20%">Fecha</th><th style="width:28%">Especialidad</th>'
            '<th style="width:26%">Tipo</th><th style="width:20%">Estado</th>'
            f'</tr></thead><tbody>{filas_idx}</tbody></table></section>'
        )

        # Bloques detallados por consulta
        bloques: list[str] = []
        medicos_cache: dict[uuid.UUID, Usuario | None] = {}
        for idx, c in enumerate(consultas):
            if c.id_medico not in medicos_cache:
                medicos_cache[c.id_medico] = (
                    await db.execute(select(Usuario).where(Usuario.id == c.id_medico))
                ).scalar_one_or_none()
            med = medicos_cache[c.id_medico]
            adjuntos, dicom, snapshots = await _cargar_anexos(db, c.id)

            header_cls = "mast" if c.especialidad == "Mastología" else ("cir" if c.especialidad == "Cirugía General" else "gin")
            estado_txt = "FIRMADO" if c.informe_firmado else "BORRADOR"
            med_txt = f" | Dr(a). {_esc(med.nombre_completo)}" if med else ""

            if c.especialidad == "Mastología":
                det = (await db.execute(select(ConsultaMastologia).where(ConsultaMastologia.id_consulta == c.id))).scalar_one_or_none()
                body = _contenido_mastologia_html(c, det, adjuntos, dicom, snapshots) if det else '<p class="muted">Sin detalle asociado.</p>'
            elif c.especialidad == "Cirugía General":
                det = (await db.execute(select(ConsultaCirugiaGeneral).where(ConsultaCirugiaGeneral.id_consulta == c.id))).scalar_one_or_none()
                body = _contenido_cirugia_html(c, det, adjuntos, dicom, snapshots) if det else '<p class="muted">Sin detalle asociado.</p>'
            else:
                det = (await db.execute(select(ConsultaGinecologiaObstetricia).where(ConsultaGinecologiaObstetricia.id_consulta == c.id))).scalar_one_or_none()
                body = _contenido_ginecologia_html(c, det, adjuntos, dicom, snapshots) if det else '<p class="muted">Sin detalle asociado.</p>'

            bloques.append(
                f'<div class="consulta-card">'
                f'<div class="consulta-card-header {header_cls}">'
                f'#{idx + 1} &middot; {_esc(c.especialidad)} &mdash; {_esc(c.tipo_consulta)} '
                f'| {_fecha(c.fecha_consulta)} | {estado_txt}{med_txt}'
                f'</div>'
                f'<div class="consulta-card-body">{body}</div>'
                f'</div>'
            )
        detalles_html = "".join(bloques)

    nro_informe = f"EXP-{paciente.nro_expediente}"
    doc = (
        f'<!DOCTYPE html><html lang="es"><head><meta charset="UTF-8">'
        f'<title>Expediente Clínico — {nro_informe}</title><style>{CSS_INFORME}</style></head><body>'
        f'{_header_html("Expediente Clínico Cronológico", "Historial Completo de Consultas y Resultados", nro_informe, _fecha(datetime.now(timezone.utc)))}'
        f'{_paciente_html(paciente, medico_solicitante)}'
        f'{filtros_html}'
        f'{kpis_html}'
        f'{indice_html}'
        f'{detalles_html}'
        f'{_footer_html(medico_solicitante, False)}'
        '</body></html>'
    )
    pdf_bytes, media = _generar_pdf_bytes(doc)
    logger.info(f"✅ PDF Expediente Cronológico generado: {nro_informe} ({len(consultas)} consultas, {len(pdf_bytes)} bytes, {media})")
    return _streaming_pdf(pdf_bytes, media, f"expediente_completo_{paciente.nro_expediente}.pdf")
