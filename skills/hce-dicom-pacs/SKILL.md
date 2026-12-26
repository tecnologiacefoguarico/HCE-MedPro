---
name: hce-dicom-pacs
description: >
  Skill especializada en integración DICOM y PACS para el Sistema HCE Médico.
  Dominio experto en: protocolo DICOM (C-STORE, C-FIND, C-MOVE, WADO-RS, STOW-RS),
  configuración avanzada de Orthanc (plugins PostgreSQL, DICOMweb, autorización),
  OHIF Viewer 3.x configuración e integración con Orthanc, worklist DICOM para
  conexión con mamógrafos y ecógrafos, bridge FastAPI↔Orthanc REST API,
  manejo de estudios por modalidad (MG mamografía, US ecografía, MR resonancia,
  CT tomografía), vinculación de estudios DICOM con consultas clínicas del HCE,
  y solución de problemas de conectividad DICOM.
  
  USAR SIEMPRE QUE se trabaje en: integración PACS, configuración Orthanc,
  OHIF Viewer, manejo de imágenes DICOM, vinculación estudios-consulta,
  worklist médico, conectividad con equipos médicos (mamógrafo, ecógrafo),
  OrthancService en FastAPI, API DICOMweb, o cualquier aspecto del módulo
  de imágenes diagnósticas del HCE. También activar para troubleshooting DICOM.
---

# Skill DICOM & PACS — HCE Médico

## Conceptos DICOM Esenciales

### Jerarquía de datos DICOM
```
Paciente (Patient)
└── Estudio (Study)     → StudyInstanceUID (único global)
    └── Serie (Series)  → SeriesInstanceUID
        └── Instancia (Instance/Image) → SOPInstanceUID
```

### Modalidades soportadas en el HCE
```python
MODALIDADES_HCE = {
    "MG": {
        "nombre": "Mamografía",
        "descripcion": "Estudio mamario de detección y diagnóstico",
        "especialidad": "Mastología",
        "prioridad_visualizacion": 1
    },
    "US": {
        "nombre": "Ecografía / Ultrasonido",
        "descripcion": "Ultrasonografía mamaria, tiroidea o abdominal",
        "especialidad": ["Mastología", "Cirugía General"],
        "prioridad_visualizacion": 2
    },
    "MR": {
        "nombre": "Resonancia Magnética",
        "descripcion": "RM mamaria de alta resolución",
        "especialidad": "Mastología",
        "prioridad_visualizacion": 3
    },
    "CT": {
        "nombre": "Tomografía Computada",
        "descripcion": "TC de tórax/abdomen para estadificación",
        "especialidad": ["Mastología", "Cirugía General"],
        "prioridad_visualizacion": 3
    },
    "NM": {
        "nombre": "Medicina Nuclear",
        "descripcion": "Centellografía ósea, PET-CT",
        "especialidad": "Mastología",
        "prioridad_visualizacion": 4
    },
    "CR": {
        "nombre": "Radiografía Digital",
        "descripcion": "Rx tórax preoperatorio",
        "especialidad": "Cirugía General",
        "prioridad_visualizacion": 5
    }
}
```

---

## Configuración Orthanc — orthanc.json Completo

```json
{
  "Name": "HCE-MedPro-PACS",
  "StorageDirectory": "/var/lib/orthanc/db",
  
  "HttpServerEnabled": true,
  "HttpPort": 8042,
  "HttpDescribeErrors": false,
  
  "DicomServerEnabled": true,
  "DicomPort": 4242,
  "DicomScuTimeout": 10,
  
  "AuthenticationEnabled": true,
  "RegisteredUsers": {
    "admin": "${ORTHANC_ADMIN_PASS}",
    "hce_backend": "${ORTHANC_BACKEND_PASS}",
    "ohif_viewer": "${ORTHANC_OHIF_PASS}"
  },
  
  "RemoteAccessAllowed": true,
  "SslEnabled": false,
  
  "DicomAet": "HCE-MEDPRO",
  "DicomCheckCalledAet": false,
  
  "DicomModalities": {
    "MAMOGRAFO_01": {
      "AET": "MAMOGRAFO",
      "Host": "192.168.1.100",
      "Port": 104,
      "Manufacturer": "Generic"
    },
    "ECOGRAFO_01": {
      "AET": "ECOGRAFO",
      "Host": "192.168.1.101", 
      "Port": 104,
      "Manufacturer": "Generic"
    },
    "OHIF": {
      "AET": "OHIF",
      "Host": "ohif",
      "Port": 11112,
      "Manufacturer": "Generic"
    }
  },
  
  "OrthancPeers": {},
  
  "StorageCompression": false,
  "DeidentifyLogs": false,
  
  "Plugins": [
    "/usr/share/orthanc/plugins/libOrthancPostgreSQL.so",
    "/usr/share/orthanc/plugins/libOrthancDicomWeb.so",
    "/usr/share/orthanc/plugins/libOrthancAuthorization.so"
  ],
  
  "PostgreSQL": {
    "EnableIndex": true,
    "EnableStorage": false,
    "Host": "postgres",
    "Port": 5432,
    "Database": "orthanc_db",
    "Username": "orthanc_user",
    "Password": "${ORTHANC_DB_PASS}",
    "EnableSsl": false,
    "MaximumConnectionRetries": 10,
    "ConnectionRetryInterval": 5,
    "IndexConnectionsCount": 5
  },
  
  "DicomWeb": {
    "Enable": true,
    "Root": "/dicom-web/",
    "EnableWado": true,
    "WadoRoot": "/wado",
    "Ssl": false,
    "QidoCaseSensitive": false,
    "Host": "orthanc",
    "StudiesMetadata": "Full",
    "SeriesMetadata": "Full"
  },
  
  "JobsHistorySize": 10,
  "SaveJobs": false,
  "KeepAlive": true,
  "HttpKeepAlive": true,
  "TcpNoDelay": true,
  
  "Worklists": {
    "Enable": false,
    "Database": "/var/lib/orthanc/worklists"
  },
  
  "WebDavEnabled": false
}
```

---

## OrthancService — FastAPI Bridge

```python
# app/services/orthanc_service.py
import httpx
from typing import Optional
from app.config import settings
import logging

logger = logging.getLogger(__name__)

class OrthancService:
    """
    Servicio de integración con Orthanc PACS.
    Todas las operaciones con imágenes médicas pasan por aquí.
    """
    
    def __init__(self):
        self.base_url = settings.ORTHANC_URL
        self.auth = (settings.ORTHANC_USER, settings.ORTHANC_PASS)
        self.client = httpx.AsyncClient(
            base_url=self.base_url,
            auth=self.auth,
            timeout=30.0
        )
    
    async def get_system_info(self) -> dict:
        """Verificar conectividad con Orthanc."""
        resp = await self.client.get("/system")
        resp.raise_for_status()
        return resp.json()
    
    async def search_studies_by_patient_id(self, patient_id_dicom: str) -> list[dict]:
        """
        Buscar estudios DICOM por Patient ID.
        IMPORTANTE: El Patient ID en DICOM debe coincidir con la cédula del paciente.
        """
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
    
    async def get_study_details(self, study_orthanc_id: str) -> dict:
        """Obtener detalles completos de un estudio."""
        resp = await self.client.get(f"/studies/{study_orthanc_id}")
        resp.raise_for_status()
        return self._format_study(resp.json())
    
    async def get_study_series(self, study_orthanc_id: str) -> list[dict]:
        """Obtener todas las series de un estudio."""
        resp = await self.client.get(f"/studies/{study_orthanc_id}/series")
        resp.raise_for_status()
        return resp.json()
    
    async def get_instance_thumbnail(
        self, instance_id: str, width: int = 256
    ) -> bytes:
        """Obtener thumbnail PNG de una instancia DICOM."""
        resp = await self.client.get(
            f"/instances/{instance_id}/preview",
            params={"width": width, "height": width, "smooth": True}
        )
        resp.raise_for_status()
        return resp.content
    
    async def get_ohif_viewer_url(self, study_instance_uid: str) -> str:
        """Genera URL directa para abrir estudio en OHIF Viewer."""
        ohif_base = settings.OHIF_VIEWER_URL
        return f"{ohif_base}/viewer?StudyInstanceUIDs={study_instance_uid}"
    
    async def delete_study(self, study_orthanc_id: str) -> bool:
        """
        Eliminar estudio del PACS.
        ADVERTENCIA: Operación irreversible. Requiere confirmación.
        Solo permitido para rol ARQUITECTO_SISTEMA.
        """
        resp = await self.client.delete(f"/studies/{study_orthanc_id}")
        return resp.status_code == 200
    
    async def get_dicomweb_qido_studies(
        self, 
        patient_id: Optional[str] = None,
        modality: Optional[str] = None,
        limit: int = 20
    ) -> list[dict]:
        """
        Búsqueda vía DICOMweb QIDO-RS.
        Compatible con OHIF Viewer directamente.
        """
        params = {"limit": limit, "offset": 0}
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
    
    def _format_study(self, orthanc_study: dict) -> dict:
        """Formatea un estudio Orthanc al formato HCE estándar."""
        tags = orthanc_study.get("MainDicomTags", {})
        patient_tags = orthanc_study.get("PatientMainDicomTags", {})
        
        return {
            "orthanc_id": orthanc_study.get("ID"),
            "study_instance_uid": tags.get("StudyInstanceUID"),
            "study_date": tags.get("StudyDate"),
            "study_time": tags.get("StudyTime"),
            "study_description": tags.get("StudyDescription", "Sin descripción"),
            "modalities": orthanc_study.get("RequestedTags", {}).get("ModalitiesInStudy", ""),
            "number_of_series": len(orthanc_study.get("Series", [])),
            "patient_id_dicom": patient_tags.get("PatientID"),
            "patient_name": patient_tags.get("PatientName"),
            "referring_physician": tags.get("ReferringPhysicianName", ""),
            "ohif_url": None  # Se llena cuando se necesita
        }
```

---

## Router FastAPI — Endpoints PACS

```python
# app/routers/pacs.py
from fastapi import APIRouter, Depends, HTTPException, status
from typing import Optional
from app.services.orthanc_service import OrthancService
from app.models.consulta import ConsultaMastologia
from app.auth import get_current_user

router = APIRouter(prefix="/pacs", tags=["PACS / Imágenes DICOM"])

@router.get("/pacientes/{cedula}/estudios",
    summary="Listar estudios DICOM de un paciente",
    description="Obtiene todos los estudios DICOM almacenados en Orthanc para el paciente indicado."
)
async def listar_estudios_paciente(
    cedula: str,
    modalidad: Optional[str] = None,
    orthanc: OrthancService = Depends(),
    usuario = Depends(get_current_user)
):
    """
    La cédula del paciente se usa como PatientID en DICOM.
    Estandarización importante: todos los equipos deben configurar
    el campo PatientID con la cédula del paciente.
    """
    estudios = await orthanc.search_studies_by_patient_id(cedula)
    
    if modalidad:
        estudios = [e for e in estudios if modalidad in e.get("modalities", "")]
    
    return {
        "cedula": cedula,
        "total_estudios": len(estudios),
        "estudios": estudios
    }

@router.get("/estudios/{orthanc_id}/viewer",
    summary="Obtener URL del visor OHIF"
)
async def obtener_url_viewer(
    orthanc_id: str,
    orthanc: OrthancService = Depends(),
    usuario = Depends(get_current_user)
):
    """Retorna la URL directa para abrir el estudio en OHIF Viewer."""
    estudio = await orthanc.get_study_details(orthanc_id)
    study_uid = estudio["study_instance_uid"]
    url = await orthanc.get_ohif_viewer_url(study_uid)
    return {"ohif_url": url, "study_instance_uid": study_uid}

@router.post("/consultas/{consulta_id}/asociar-estudio",
    summary="Asociar estudio DICOM a una consulta"
)
async def asociar_estudio(
    consulta_id: str,
    orthanc_study_id: str,
    db = Depends(get_db),
    usuario = Depends(get_current_user)
):
    """
    Vincula un estudio DICOM con una consulta específica.
    Permite ver las imágenes directamente desde el expediente del paciente.
    """
    # Verificar que el estudio existe en Orthanc
    # Verificar que la consulta pertenece al mismo paciente
    # Guardar asociación en PostgreSQL
    pass

@router.get("/health",
    summary="Verificar conectividad con Orthanc"
)
async def health_check_pacs(orthanc: OrthancService = Depends()):
    try:
        info = await orthanc.get_system_info()
        return {"status": "online", "orthanc_version": info.get("Version")}
    except Exception as e:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"PACS no disponible: {str(e)}"
        )
```

---

## Troubleshooting DICOM

### Problemas comunes y soluciones

```bash
# 1. Verificar que Orthanc está corriendo
curl -u admin:pass http://localhost:8042/system

# 2. Probar conectividad DICOM (C-ECHO) desde el servidor
docker exec -it hce-orthanc echoscu -v localhost 4242

# 3. Verificar que el mamógrafo puede enviar estudios (C-ECHO reverso)
docker exec -it hce-orthanc echoscu -v 192.168.1.100 104 -aec MAMOGRAFO

# 4. Ver logs de Orthanc en tiempo real
docker logs -f hce-orthanc

# 5. Listar todos los estudios en Orthanc
curl -u admin:pass http://localhost:8042/studies | python3 -m json.tool

# 6. Verificar plugin DICOMweb activo
curl -u admin:pass http://localhost:8042/plugins | grep dicom-web

# 7. Test OHIF puede acceder a Orthanc
curl "http://localhost:8042/dicom-web/studies?PatientID=12345678"

# 8. Problema: Equipos no pueden enviar estudios
# Solución: Verificar AET y puertos en orthanc.json → DicomModalities
# El AET del equipo debe coincidir exactamente (case-sensitive)

# 9. Problema: Imágenes no se ven en OHIF
# Solución: Verificar configuración DICOMweb en app-config.js del OHIF
# El qidoRoot debe apuntar a: http://[host]/pacs/dicom-web
```

---

## Configuración OHIF para Orthanc

```javascript
// ohif/app-config.js — Configuración completa para producción
window.config = {
  routerBasename: '/viewer',
  showStudyList: true,
  
  dataSources: [{
    namespace: '@ohif/extension-default.dataSourcesModule.dicomweb',
    sourceName: 'dicomweb',
    configuration: {
      friendlyName: 'HCE-MedPro PACS',
      name: 'orthanc',
      // Apunta al Orthanc vía Nginx reverse proxy
      wadoUriRoot: '/pacs/wado',
      qidoRoot: '/pacs/dicom-web',
      wadoRoot: '/pacs/dicom-web',
      qidoSupportsIncludeField: false,
      imageRendering: 'wadors',
      thumbnailRendering: 'wadors',
      enableStudyLazyLoad: true,
      supportsFuzzyMatching: false,
      supportsWildcard: true,
      omitQuotationForMultipartRequest: true,
      requestOptions: {
        auth: 'ohif_viewer:${ORTHANC_OHIF_PASS}',
      },
    },
  }],
  
  defaultDataSourceName: 'dicomweb',
  
  // Herramientas de visualización diagnóstica
  hotkeys: [
    { commandName: 'incrementActiveViewport', label: 'Siguiente', keys: ['ArrowRight'] },
    { commandName: 'decrementActiveViewport', label: 'Anterior', keys: ['ArrowLeft'] },
    { commandName: 'rotateViewportCW', label: 'Rotar', keys: ['r'] },
    { commandName: 'flipViewportHorizontal', label: 'Espejo H', keys: ['h'] },
    { commandName: 'flipViewportVertical', label: 'Espejo V', keys: ['v'] },
    { commandName: 'toggleCine', label: 'Cine', keys: ['Space'] },
    { commandName: 'invertViewport', label: 'Invertir', keys: ['i'] },
    { commandName: 'resetViewport', label: 'Reset', keys: ['Escape'] },
  ],
};
```
