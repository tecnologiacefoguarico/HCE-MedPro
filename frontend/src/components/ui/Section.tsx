import React, { useState } from 'react';
import { ChevronDown, ChevronUp } from 'lucide-react';

interface SectionProps {
  titulo: string;
  subtitulo?: string;
  children: React.ReactNode;
  defaultOpen?: boolean;
}

export const Section: React.FC<SectionProps> = ({
  titulo, subtitulo, children, defaultOpen = true,
}) => {
  const [abierta, setAbierta] = useState(defaultOpen);
  return (
    <div style={{ marginTop: '20px', border: '1px solid var(--border-color)', borderRadius: 'var(--radius-lg)', overflow: 'hidden' }}>
      <button
        onClick={() => setAbierta(!abierta)}
        style={{
          width: '100%',
          padding: '14px 20px',
          display: 'flex',
          justifyContent: 'space-between',
          alignItems: 'center',
          background: 'var(--bg-elevated)',
          border: 'none',
          cursor: 'pointer',
          textAlign: 'left',
        }}
      >
        <div>
          <div style={{ fontWeight: 700, fontSize: '0.95rem' }}>{titulo}</div>
          {subtitulo && <div style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '2px' }}>{subtitulo}</div>}
        </div>
        {abierta ? <ChevronUp size={18} /> : <ChevronDown size={18} />}
      </button>
      {abierta && <div style={{ padding: '20px', background: 'var(--surface)' }}>{children}</div>}
    </div>
  );
};
