// frontend/src/components/ui/Card.tsx
import React from 'react';
import type { CSSProperties, ReactNode } from 'react';

interface Props {
  title?: ReactNode;
  subtitle?: ReactNode;
  actions?: ReactNode;
  children: ReactNode;
  style?: CSSProperties;
  bodyStyle?: CSSProperties;
}

export const Card: React.FC<Props> = ({
  title,
  subtitle,
  actions,
  children,
  style,
  bodyStyle,
}) => {
  const cardCss: CSSProperties = {
    background: 'var(--surface)',
    border: '1px solid var(--border-color)',
    borderRadius: 'var(--radius-lg)',
    overflow: 'hidden',
    boxShadow: 'var(--shadow-md)',
    ...style,
  };
  const headerCss: CSSProperties = {
    padding: '16px 20px',
    borderBottom: '1px solid var(--border-color)',
    display: 'flex',
    justifyContent: 'space-between',
    alignItems: 'center',
    gap: '12px',
  };
  const body: CSSProperties = {
    padding: '20px',
    ...bodyStyle,
  };
  return (
    <div className="card" style={cardCss}>
      {(title || actions) && (
        <div style={headerCss}>
          <div>
            {title && (
              <h3 style={{ fontSize: '1rem', fontWeight: 700, color: 'var(--text-primary)' }}>
                {title}
              </h3>
            )}
            {subtitle && (
              <p style={{ fontSize: '0.8rem', color: 'var(--text-secondary)', marginTop: '2px' }}>
                {subtitle}
              </p>
            )}
          </div>
          {actions && <div>{actions}</div>}
        </div>
      )}
      <div style={body}>{children}</div>
    </div>
  );
};
