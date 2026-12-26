// frontend/src/components/ui/Button.tsx
import React from 'react';
import type { CSSProperties, ReactNode } from 'react';

type Variant = 'primary' | 'secondary' | 'ghost' | 'danger' | 'success';
type Size = 'sm' | 'md' | 'lg';

interface Props extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: Variant;
  size?: Size;
  leftIcon?: ReactNode;
  rightIcon?: ReactNode;
  loading?: boolean;
  block?: boolean;
}

const variantStyle: Record<Variant, CSSProperties> = {
  primary: {
    background: 'linear-gradient(135deg, var(--primary), var(--primary-hover))',
    color: 'white',
    border: '1px solid var(--primary)',
  },
  secondary: {
    background: 'var(--surface)',
    color: 'var(--text-primary)',
    border: '1px solid var(--border-color)',
  },
  ghost: {
    background: 'transparent',
    color: 'var(--text-primary)',
    border: '1px solid transparent',
  },
  danger: {
    background: 'var(--danger, #dc2626)',
    color: 'white',
    border: '1px solid var(--danger, #dc2626)',
  },
  success: {
    background: 'var(--success, #16a34a)',
    color: 'white',
    border: '1px solid var(--success, #16a34a)',
  },
};

const sizeStyle: Record<Size, CSSProperties> = {
  sm: { padding: '6px 12px', fontSize: '0.8rem', borderRadius: 'var(--radius-sm)' },
  md: { padding: '10px 18px', fontSize: '0.9rem', borderRadius: 'var(--radius-md)' },
  lg: { padding: '14px 24px', fontSize: '1rem', borderRadius: 'var(--radius-md)' },
};

export const Button: React.FC<Props> = ({
  variant = 'primary',
  size = 'md',
  leftIcon,
  rightIcon,
  loading,
  block,
  children,
  style,
  disabled,
  ...rest
}) => {
  const css: CSSProperties = {
    ...variantStyle[variant],
    ...sizeStyle[size],
    display: 'inline-flex',
    alignItems: 'center',
    justifyContent: 'center',
    gap: '8px',
    fontWeight: 600,
    cursor: disabled || loading ? 'not-allowed' : 'pointer',
    opacity: disabled || loading ? 0.6 : 1,
    transition: 'var(--transition)',
    width: block ? '100%' : 'auto',
    ...style,
  };
  return (
    <button {...rest} disabled={disabled || loading} style={css}>
      {loading ? <span className="spinner" /> : leftIcon}
      {children}
      {rightIcon}
    </button>
  );
};
