// frontend/src/components/Header.tsx
import React from 'react';
import { Activity, LogOut, User, Sun, Moon } from 'lucide-react';
import type { Usuario, Rol } from '../types';

interface HeaderProps {
  usuario: Usuario | null;
  onLogout: () => void;
  onSwitchRol?: (rol: Rol) => void;
  theme: 'light' | 'dark';
  toggleTheme: () => void;
}

export const Header: React.FC<HeaderProps> = ({
  usuario,
  onLogout,
  onSwitchRol,
  theme,
  toggleTheme,
}) => {
  const getRolLabel = (rol: Rol) => {
    switch (rol) {
      case 'ARQUITECTO_SISTEMA':
        return 'Arquitecto del Sistema';
      case 'MEDICO_MASTOLOGIA':
        return 'Especialista en Mastología';
      case 'MEDICO_CIRUGIA':
        return 'Especialista en Cirugía General';
      case 'MEDICO_GINECO_OBSTETRICIA':
        return 'Especialista en Ginecología y Obstetricia';
      case 'ENFERMERIA':
        return 'Personal de Enfermería';
      case 'LECTURA':
        return 'Auditoría / Lectura';
      default:
        return rol;
    }
  };

  return (
    <header className="glass-panel hce-header">
      <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
        <div style={{
          background: 'linear-gradient(135deg, var(--primary), var(--accent))',
          padding: '8px',
          borderRadius: '10px',
          color: 'white',
          display: 'flex',
          alignItems: 'center',
          justifyContent: 'center'
        }}>
          <Activity size={24} />
        </div>
        <div>
          <h1 style={{ fontSize: '1.25rem', fontFamily: 'var(--font-heading)', fontWeight: '800', letterSpacing: '-0.5px' }}>
            HCE-<span className="gradient-text">MedPro</span>
          </h1>
          <p className="hce-hide-mobile" style={{ fontSize: '0.7rem', color: 'var(--text-secondary)', fontWeight: '500' }}>v2.0 Enterprise On-Premise</p>
        </div>
      </div>

      <div style={{ display: 'flex', alignItems: 'center', gap: '12px', flexWrap: 'wrap' }}>
        {usuario && onSwitchRol && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '8px', background: 'rgba(0,0,0,0.05)', padding: '4px', borderRadius: 'var(--radius-sm)' }}>
            <span style={{ fontSize: '0.75rem', fontWeight: '600', color: 'var(--text-secondary)', paddingLeft: '6px' }}>Rol Demo:</span>
            {(['MEDICO_MASTOLOGIA', 'MEDICO_CIRUGIA', 'MEDICO_GINECO_OBSTETRICIA', 'ENFERMERIA', 'ARQUITECTO_SISTEMA'] as Rol[]).map((r) => (
              <button
                key={r}
                onClick={() => onSwitchRol(r)}
                style={{
                  fontSize: '0.7rem',
                  padding: '4px 8px',
                  borderRadius: '6px',
                  border: 'none',
                  cursor: 'pointer',
                  fontWeight: '600',
                  background: usuario.rol === r ? 'var(--primary)' : 'transparent',
                  color: usuario.rol === r ? 'white' : 'var(--text-secondary)',
                  transition: 'var(--transition)'
                }}
              >
                {r.replace('MEDICO_', '').replace('_SISTEMA', '')}
              </button>
            ))}
          </div>
        )}

        <button 
          onClick={toggleTheme} 
          style={{
            background: 'none',
            border: 'none',
            color: 'var(--text-secondary)',
            cursor: 'pointer',
            padding: '4px',
            display: 'flex',
            alignItems: 'center'
          }}
          title={theme === 'dark' ? 'Modo Claro' : 'Modo Oscuro'}
        >
          {theme === 'dark' ? <Sun size={20} /> : <Moon size={20} />}
        </button>

        {usuario && (
          <div style={{ display: 'flex', alignItems: 'center', gap: '12px' }}>
            <div className="hce-hide-mobile" style={{ display: 'flex', flexDirection: 'column', alignItems: 'flex-end' }}>
              <span style={{ fontSize: '0.85rem', fontWeight: '600', color: 'var(--text-primary)' }}>
                Dr. {usuario.nombre} {usuario.apellido}
              </span>
              <span style={{ 
                fontSize: '0.7rem', 
                fontWeight: '700', 
                padding: '2px 8px', 
                borderRadius: '12px',
                marginTop: '2px',
                backgroundColor: 'var(--primary-light)',
                color: 'var(--primary)',
                border: '1px solid rgba(15, 118, 110, 0.2)'
              }}>
                {getRolLabel(usuario.rol)}
              </span>
            </div>
            
            <div style={{
              width: '38px',
              height: '38px',
              borderRadius: '50%',
              backgroundColor: 'var(--border-color)',
              display: 'flex',
              alignItems: 'center',
              justifyContent: 'center',
              color: 'var(--text-secondary)',
              border: '2px solid var(--primary)'
            }}>
              <User size={20} />
            </div>

            <button 
              onClick={onLogout}
              className="btn btn-secondary" 
              style={{ padding: '6px 12px', fontSize: '0.8rem', display: 'flex', gap: '6px', alignItems: 'center' }}
              title="Cerrar Sesión"
            >
              <LogOut size={14} />
              <span className="hce-hide-mobile">Cerrar Sesión</span>
            </button>
          </div>
        )}
      </div>
    </header>
  );
};
