// frontend/src/components/pacs/OhifViewer.tsx
// Iframe con el visor OHIF que consume DICOMweb del Orthanc local

import React from 'react';
import { Card } from '../ui';

interface Props {
  studyInstanceUid?: string;
  orthancStudyId?: string;
  height?: number | string;
}

export const OhifViewer: React.FC<Props> = ({ studyInstanceUid, height = 600 }) => {
  // OHIF está detrás de nginx en /viewer; DICOMweb de Orthanc en /pacs
  let src = '/viewer/';
  if (studyInstanceUid) {
    src = `/viewer/?studyInstanceUIDs=${encodeURIComponent(studyInstanceUid)}`;
  }
  return (
    <Card
      title="Visor DICOM — OHIF"
      subtitle="Mamografías / Ecografías / Resonancia"
      style={{ padding: 0 }}
    >
      <div style={{ position: 'relative', width: '100%', height }}>
        <iframe
          src={src}
          title="OHIF DICOM Viewer"
          style={{
            width: '100%',
            height,
            border: 'none',
            borderRadius: 'var(--radius-lg)',
            background: '#000',
          }}
          allow="fullscreen"
          referrerPolicy="origin"
        />
      </div>
    </Card>
  );
};

interface ThumbnailListProps {
  estudios: Array<{
    orthanc_id: string;
    study_instance_uid: string;
    study_description?: string;
    modalities?: string;
    study_date?: string;
    ohif_url?: string;
  }>;
  onSelect?: (e: { study_instance_uid: string; orthanc_id: string }) => void;
}

export const EstudioThumbnails: React.FC<ThumbnailListProps> = ({ estudios, onSelect }) => {
  if (!estudios.length) {
    return (
      <div style={{ padding: '16px', color: 'var(--text-secondary)', textAlign: 'center' }}>
        No hay estudios DICOM asociados para este paciente.
      </div>
    );
  }
  return (
    <div style={{ display: 'grid', gridTemplateColumns: 'repeat(auto-fill, minmax(220px, 1fr))', gap: '12px' }}>
      {estudios.map((e) => (
        <button
          key={e.orthanc_id}
          onClick={() => onSelect?.({ study_instance_uid: e.study_instance_uid, orthanc_id: e.orthanc_id })}
          style={{
            background: 'var(--surface)',
            border: '1px solid var(--border-color)',
            borderRadius: 'var(--radius-md)',
            padding: '12px',
            textAlign: 'left',
            cursor: onSelect ? 'pointer' : 'default',
            transition: 'var(--transition)',
          }}
        >
          <div style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', textTransform: 'uppercase' }}>
            {e.modalities || 'DICOM'}
          </div>
          <div style={{ fontWeight: 600, marginTop: '4px', color: 'var(--text-primary)' }}>
            {e.study_description || 'Estudio sin descripción'}
          </div>
          <div style={{ fontSize: '0.75rem', color: 'var(--text-secondary)', marginTop: '4px' }}>
            {e.study_date}
          </div>
        </button>
      ))}
    </div>
  );
};
