# ═══════════════════════════════════════════════════════════
# app/services/orthanc_service.py — Bridge de Integración PACS Orthanc
# HCE-MedPro v2.0
# ═══════════════════════════════════════════════════════════
import httpx
from typing import Optional, List, Dict, Any
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class OrthancService:
    """
    Servicio de integración con Orthanc PACS.
    Gestión de imágenes médicas DICOM, comunicación con API REST de Orthanc
    y generación de URLs para visualización diagnóstica en OHIF Viewer.
    """

    def __init__(self):
        self.base_url = settings.ORTHANC_URL
        self.auth = (settings.ORTHANC_USER, settings.ORTHANC_PASS)
        # Cliente asíncrono configurado con la base URL y credenciales de autenticación básica
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            auth=self.auth,
            timeout=30.0
        )

    async def cerrar_cliente(self):
        """Cierra el cliente HTTPX para liberar recursos."""
        await self.client.aclose()

    async def get_system_info(self) -> Dict[str, Any]:
        """
        Verifica la salud y obtiene información general del servidor Orthanc PACS.
        Útil para pruebas de diagnóstico y conectividad DICOM.
        """
        try:
            resp = await self.client.get("/system")
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as e:
            logger.error(f"Error al conectar con Orthanc /system: {e}")
            raise e

    async def search_studies_by_patient_id(self, patient_id_dicom: str) -> List[Dict[str, Any]]:
        """
        Busca estudios en el PACS utilizando el PatientID (Cédula de Identidad del paciente).
        El PatientID de DICOM debe estar estandarizado con el documento del paciente.
        """
        try:
            resp = await self.client.post("/tools/find", json={
                "Level": "Study",
                "Query": {
                    "PatientID": patient_id_dicom
                },
                "Expand": True
            })
            resp.raise_for_status()
            studies = resp.json()
            return [self._format_study(s) for s in studies]
        except httpx.HTTPError as e:
            logger.error(f"Error buscando estudios para el PatientID {patient_id_dicom} en Orthanc: {e}")
            return []

    async def get_study_details(self, study_orthanc_id: str) -> Dict[str, Any]:
        """
        Obtiene los detalles de un estudio DICOM a partir del identificador único interno de Orthanc.
        """
        try:
            resp = await self.client.get(f"/studies/{study_orthanc_id}")
            resp.raise_for_status()
            return self._format_study(resp.json())
        except httpx.HTTPError as e:
            logger.error(f"Error obteniendo detalles del estudio {study_orthanc_id}: {e}")
            raise e

    async def get_study_series(self, study_orthanc_id: str) -> List[Dict[str, Any]]:
        """
        Obtiene el listado de series asociadas a un estudio.
        """
        try:
            resp = await self.client.get(f"/studies/{study_orthanc_id}/series")
            resp.raise_for_status()
            series_list = resp.json()
            return [self._format_series(s) for s in series_list]
        except httpx.HTTPError as e:
            logger.error(f"Error obteniendo series del estudio {study_orthanc_id}: {e}")
            raise e

    async def get_instance_thumbnail(self, instance_id: str, width: int = 256) -> bytes:
        """
        Obtiene el preview/thumbnail en formato PNG de una instancia DICOM.
        Útil para previsualizar imágenes en la galería del HCE.
        """
        try:
            resp = await self.client.get(
                f"/instances/{instance_id}/preview",
                params={"width": width, "height": width, "smooth": True}
            )
            resp.raise_for_status()
            return resp.content
        except httpx.HTTPError as e:
            logger.error(f"Error al obtener thumbnail de la instancia {instance_id}: {e}")
            raise e

    async def get_ohif_viewer_url(self, study_instance_uid: str) -> str:
        """
        Genera la URL directa del visor OHIF para cargar un estudio a partir de su StudyInstanceUID.
        """
        ohif_base = settings.OHIF_VIEWER_URL
        return f"{ohif_base}/viewer?StudyInstanceUIDs={study_instance_uid}"

    async def get_ohif_comparison_url(self, study_instance_uids: List[str]) -> str:
        """
        Genera la URL del visor OHIF para abrir múltiples estudios lado a lado (comparación histórica).
        """
        uids_joined = ",".join(study_instance_uids)
        ohif_base = settings.OHIF_VIEWER_URL
        return f"{ohif_base}/viewer?StudyInstanceUIDs={uids_joined}"

    async def delete_study(self, study_orthanc_id: str) -> bool:
        """
        Elimina un estudio de Orthanc de forma permanente (acción administrativa).
        Requiere confirmación y privilegios de ARQUITECTO_SISTEMA a nivel de API.
        """
        try:
            resp = await self.client.delete(f"/studies/{study_orthanc_id}")
            return resp.status_code == 200
        except httpx.HTTPError as e:
            logger.error(f"Error eliminando el estudio {study_orthanc_id}: {e}")
            return False

    async def get_dicomweb_qido_studies(
        self,
        patient_id: Optional[str] = None,
        modality: Optional[str] = None,
        limit: int = 20
    ) -> List[Dict[str, Any]]:
        """
        Búsqueda de estudios DICOM vía DICOMweb QIDO-RS.
        Esta interfaz es consumida directamente por OHIF y otras integraciones estandarizadas.
        """
        try:
            params: Dict[str, Any] = {"limit": limit, "offset": 0}
            if patient_id:
                params["PatientID"] = patient_id
            if modality:
                params["ModalitiesInStudy"] = modality

            resp = await self.client.get(
                "/dicom-web/studies",
                params=params,
                headers={"Accept": "application/dicom+json"}
            )
            resp.raise_for_status()
            return resp.json()
        except httpx.HTTPError as e:
            logger.error(f"Error en consulta QIDO-RS DICOMweb: {e}")
            return []

    def _format_study(self, orthanc_study: Dict[str, Any]) -> Dict[str, Any]:
        """Formatea un estudio crudo de Orthanc al formato estructurado del HCE."""
        tags = orthanc_study.get("MainDicomTags", {})
        patient_tags = orthanc_study.get("PatientMainDicomTags", {})
        requested_tags = orthanc_study.get("RequestedTags", {})

        modalities = requested_tags.get("ModalitiesInStudy", "")
        if not modalities and "Series" in orthanc_study:
            # Si no está en RequestedTags, se puede inferir o buscar
            modalities = ""

        return {
            "orthanc_id": orthanc_study.get("ID"),
            "study_instance_uid": tags.get("StudyInstanceUID"),
            "study_date": tags.get("StudyDate"),
            "study_time": tags.get("StudyTime"),
            "study_description": tags.get("StudyDescription", "Sin descripción"),
            "modalities": modalities,
            "number_of_series": len(orthanc_study.get("Series", [])),
            "patient_id_dicom": patient_tags.get("PatientID"),
            "patient_name": patient_tags.get("PatientName"),
            "referring_physician": tags.get("ReferringPhysicianName", ""),
            "ohif_url": f"{settings.OHIF_VIEWER_URL}/viewer?StudyInstanceUIDs={tags.get('StudyInstanceUID')}" if tags.get("StudyInstanceUID") else None
        }

    def _format_series(self, orthanc_series: Dict[str, Any]) -> Dict[str, Any]:
        """Formatea los datos de una serie de imágenes DICOM."""
        tags = orthanc_series.get("MainDicomTags", {})
        return {
            "orthanc_id": orthanc_series.get("ID"),
            "series_instance_uid": tags.get("SeriesInstanceUID"),
            "series_number": tags.get("SeriesNumber", "1"),
            "modality": tags.get("Modality"),
            "description": tags.get("SeriesDescription", "Sin descripción"),
            "number_of_instances": len(orthanc_series.get("Instances", []))
        }
