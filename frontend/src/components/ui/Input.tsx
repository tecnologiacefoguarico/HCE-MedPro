// frontend/src/components/ui/Input.tsx
import React from 'react';

interface Props extends React.InputHTMLAttributes<HTMLInputElement> {
  label?: string;
  error?: string;
  hint?: string;
  leftIcon?: React.ReactNode;
  rightIcon?: React.ReactNode;
}

export const Input = React.forwardRef<HTMLInputElement, Props>(
  ({ label, error, hint, leftIcon, rightIcon, style, ...rest }, ref) => {
    const wrap: React.CSSProperties = {
      display: 'flex',
      flexDirection: 'column',
      gap: '6px',
      width: '100%',
    };
    const labelCss: React.CSSProperties = {
      fontSize: '0.8rem',
      fontWeight: 600,
      color: 'var(--text-secondary)',
    };
    const inputWrap: React.CSSProperties = {
      display: 'flex',
      alignItems: 'center',
      gap: '8px',
      padding: '10px 12px',
      borderRadius: 'var(--radius-md)',
      border: `1px solid ${error ? 'var(--danger)' : 'var(--border-color)'}`,
      background: 'var(--bg-elevated)',
      transition: 'var(--transition)',
    };
    const inputCss: React.CSSProperties = {
      flex: 1,
      border: 'none',
      outline: 'none',
      background: 'transparent',
      color: 'var(--text-primary)',
      fontSize: '0.95rem',
      ...style,
    };
    return (
      <div style={wrap}>
        {label && <label style={labelCss}>{label}</label>}
        <div style={inputWrap}>
          {leftIcon}
          <input ref={ref} {...rest} style={inputCss} />
          {rightIcon}
        </div>
        {error && (
          <span style={{ color: 'var(--danger)', fontSize: '0.75rem' }}>{error}</span>
        )}
        {hint && !error && (
          <span style={{ color: 'var(--text-secondary)', fontSize: '0.75rem' }}>{hint}</span>
        )}
      </div>
    );
  },
);
Input.displayName = 'Input';
