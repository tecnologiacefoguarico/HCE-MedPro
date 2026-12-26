// frontend/src/App.tsx — Router clínico principal
import { BrowserRouter, Routes, Route, Navigate, useNavigate } from 'react-router-dom';
import { useEffect } from 'react';
import { Header } from './components/Header';
import { LoginPage } from './pages/LoginPage';
import { DashboardPage } from './pages/DashboardPage';
import { PacientesPage } from './pages/PacientesPage';
import { PacienteDetallePage } from './pages/PacienteDetallePage';
import { ConsultaMastologiaPage } from './pages/ConsultaMastologiaPage';
import { ConsultaCirugiaPage } from './pages/ConsultaCirugiaPage';
import { ConsultaGinecologiaPage } from './pages/ConsultaGinecologiaPage';
import { ConsultaDetallePage } from './pages/ConsultaDetallePage';
import { NuevoPacientePage } from './pages/NuevoPacientePage';
import { SeleccionarEspecialidadPage } from './pages/SeleccionarEspecialidadPage';
import { OhifViewer } from './components/pacs/OhifViewer';
import { useAuthStore } from './stores/authStore';
import { useThemeStore, aplicarTemaInicial } from './stores/themeStore';
import './App.css';

aplicarTemaInicial();

function AppContent() {
  const { usuario, inicializado, inicializar, cerrarSesion } = useAuthStore();
  const { theme, toggle } = useThemeStore();
  const navigate = useNavigate();

  useEffect(() => {
    inicializar();
  }, [inicializar]);

  if (!inicializado) {
    return <div className="login-bg" style={{ minHeight: '100vh' }} />;
  }

  if (!usuario) {
    return <LoginPage onLogin={() => navigate('/dashboard')} />;
  }

  const handleLogout = () => {
    cerrarSesion();
    navigate('/login');
  };

  return (
    <div style={{ minHeight: '100vh', background: 'var(--bg)' }}>
      <Header
        usuario={{
          id: usuario.id,
          nombre: usuario.nombre,
          apellido: usuario.apellido,
          cedula: usuario.cedula,
          correo: usuario.correo,
          rol: usuario.rol,
        }}
        onLogout={handleLogout}
        theme={theme}
        toggleTheme={toggle}
      />

      <main className="hce-main">
        <Routes>
          <Route path="/dashboard" element={<DashboardPage onNavigate={(p) => navigate(p)} />} />
          <Route path="/pacientes" element={<PacientesPage onSelectPaciente={(id) => navigate(`/pacientes/${id}`)} />} />
          <Route path="/pacientes/nuevo" element={<NuevoPacientePage />} />
          <Route path="/pacientes/nuevo/especialidad" element={<SeleccionarEspecialidadPage />} />
          <Route path="/pacientes/:id" element={<PacienteDetallePage />} />
          <Route path="/pacientes/:idPaciente/mastologia" element={<ConsultaMastologiaPage />} />
          <Route path="/pacientes/:idPaciente/cirugia" element={<ConsultaCirugiaPage />} />
          <Route path="/pacientes/:idPaciente/ginecologia" element={<ConsultaGinecologiaPage />} />
          <Route path="/pacientes/:idPaciente/consultas/:especialidad/:idConsulta" element={<ConsultaDetallePage />} />
          <Route path="/pacientes/:idPaciente/consultas/mastologia/:idConsulta/editar" element={<ConsultaMastologiaPage />} />
          <Route path="/pacientes/:idPaciente/mastologia/:idConsulta" element={<ConsultaMastologiaPage />} />
          {/* Rutas legacy sin paciente (desde dashboard) */}
          <Route path="/mastologia" element={<ConsultaMastologiaPage />} />
          <Route path="/cirugia" element={<ConsultaCirugiaPage />} />
          <Route path="/ginecologia" element={<ConsultaGinecologiaPage />} />
          <Route path="/pacs" element={
            <OhifViewer height={650} />
          } />
          <Route path="/reportes" element={<div style={{ padding: '40px', textAlign: 'center' }}>Módulo de reportes en desarrollo</div>} />
          <Route path="/agenda" element={<div style={{ padding: '40px', textAlign: 'center' }}>Agenda en desarrollo</div>} />
          <Route path="/" element={<Navigate to="/dashboard" replace />} />
          <Route path="*" element={<Navigate to="/dashboard" replace />} />
        </Routes>
      </main>
    </div>
  );
}

function App() {
  return (
    <BrowserRouter>
      <AppContent />
    </BrowserRouter>
  );
}

export default App;