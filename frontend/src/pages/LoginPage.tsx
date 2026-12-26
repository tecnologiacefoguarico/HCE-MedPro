// frontend/src/pages/LoginPage.tsx
import React, { useState, useEffect } from 'react';
import { Activity, LogIn, Eye, EyeOff } from 'lucide-react';
import { Button, Input } from '../components/ui';
import { useAuthStore } from '../stores/authStore';

interface Props {
  onLogin: () => void;
}

export const LoginPage: React.FC<Props> = ({ onLogin }) => {
  const { iniciarSesion, loading, error, limpiarError } = useAuthStore();
  const [correo, setCorreo] = useState('admin@hcemedpro.com');
  const [password, setPassword] = useState('Admin123!');
  const [showPwd, setShowPwd] = useState(false);

  useEffect(() => { limpiarError(); }, []);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    const ok = await iniciarSesion(correo, password);
    if (ok) onLogin();
  };

  return (
    <div className="login-bg" style={{
      minHeight: '100vh',
      display: 'flex',
      alignItems: 'center',
      justifyContent: 'center',
      padding: '20px',
    }}>
      <div className="glass-panel" style={{
        width: '100%',
        maxWidth: 400,
        padding: '36px 32px',
        borderRadius: 'var(--radius-xl)',
      }}>
        <div style={{ textAlign: 'center', marginBottom: '28px' }}>
          <div style={{
            display: 'inline-flex',
            padding: '12px',
            borderRadius: '16px',
            background: 'linear-gradient(135deg, var(--primary), var(--accent))',
            color: 'white',
            marginBottom: '16px',
          }}>
            <Activity size={32} />
          </div>
          <h1 style={{ fontFamily: 'var(--font-heading)', fontSize: '1.5rem', fontWeight: 800 }}>
            HCE-<span className="gradient-text">MedPro</span>
          </h1>
          <p style={{ color: 'var(--text-secondary)', fontSize: '0.85rem', marginTop: '4px' }}>
            Sistema de Historia Clínica Electrónica
          </p>
        </div>

        <form onSubmit={handleSubmit}>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '16px' }}>
            <Input
              label="Correo electrónico"
              type="email"
              value={correo}
              onChange={(e) => setCorreo(e.target.value)}
              placeholder="medico@institucion.com"
              required
            />
            <div>
              <Input
                label="Contraseña"
                type={showPwd ? 'text' : 'password'}
                value={password}
                onChange={(e) => setPassword(e.target.value)}
                placeholder="••••••••"
                required
              />
              <button
                type="button"
                onClick={() => setShowPwd(!showPwd)}
                style={{ position: 'relative', float: 'right', marginTop: '-30px', marginRight: '10px', background: 'none', border: 'none', cursor: 'pointer', color: 'var(--text-secondary)' }}
              >
                {showPwd ? <EyeOff size={18} /> : <Eye size={18} />}
              </button>
            </div>
          </div>

          {error && (
            <div style={{
              marginTop: '12px',
              padding: '10px 14px',
              borderRadius: 'var(--radius-md)',
              background: 'rgba(220,38,38,0.1)',
              border: '1px solid rgba(220,38,38,0.3)',
              color: 'var(--danger)',
              fontSize: '0.85rem',
            }}>
              {error}
            </div>
          )}

          <Button
            type="submit"
            block
            size="lg"
            loading={loading}
            rightIcon={<LogIn size={18} />}
            style={{ marginTop: '20px' }}
          >
            Iniciar Sesión
          </Button>
        </form>

        <p style={{
          textAlign: 'center',
          fontSize: '0.7rem',
          color: 'var(--text-secondary)',
          marginTop: '16px',
        }}>
          HCE-MedPro v2.0 · Mastología & Cirugía General
        </p>
      </div>
    </div>
  );
};