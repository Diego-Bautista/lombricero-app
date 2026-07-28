/**
 * App principal de Lombricero.
 *
 * Estructura de rutas por rol:
 *   /login                    → LoginPage (pública)
 *   /                         → Redirige según rol
 *   /dashboard                → DashboardPublico (sin login)
 *
 *   Productor:
 *   /reporte                  → Wizard de reporte (M1)
 *   /mis-unidades             → Lista de sus unidades
 *   /perfil                   → Perfil y cambiar PIN
 *
 *   Técnico / Admin:
 *   /panel                    → Panel de urgencia (M3)
 *   /alertas                  → Alertas activas
 *   /unidades                 → Gestión de unidades (M2)
 *   /participantes            → Gestión de participantes (M2)
 *   /visitas                  → Registro de visitas (M3)
 *   /produccion               → Producción y ventas (M4)
 *   /dashboard/completo       → Dashboard completo (M5)
 *
 *   Admin extra:
 *   /admin/usuarios           → Gestión de usuarios
 */

import { Routes, Route, Navigate } from 'react-router-dom'
import { useEffect } from 'react'
import { useAuthStore } from '@/stores/authStore'
import { useSyncStore } from '@/stores/syncStore'

// Layouts
import { AppLayout } from '@/components/layouts/AppLayout'
import { AuthLayout } from '@/components/layouts/AuthLayout'

// Páginas públicas
import { LoginPage } from '@/pages/auth/LoginPage'
import { DashboardPublico } from '@/pages/dashboard/DashboardPublico'

// Páginas de productor (M1)
import { ReporteWizardPage } from '@/pages/reporte/ReporteWizardPage'
import { MisUnidadesPage } from '@/pages/unidades/MisUnidadesPage'

// Páginas de técnico/admin (M2, M3)
import { PanelUrgenciaPage } from '@/pages/tecnico/PanelUrgenciaPage'
import { AlertasPage } from '@/pages/tecnico/AlertasPage'
import { UnidadesPage } from '@/pages/unidades/UnidadesPage'
import { ParticipantesPage } from '@/pages/participantes/ParticipantesPage'
import { VisitasPage } from '@/pages/tecnico/VisitasPage'

// Páginas de producción/ventas (M4)
import { ProduccionPage } from '@/pages/produccion/ProduccionPage'

// Dashboard completo (M5)
import { DashboardCompletoPage } from '@/pages/dashboard/DashboardCompletoPage'

// Admin
import { UsuariosPage } from '@/pages/admin/UsuariosPage'

// Perfil
import { PerfilPage } from '@/pages/perfil/PerfilPage'

// Guard de ruta
import { ProtectedRoute } from '@/components/ProtectedRoute'

// ── App microproductor (pública, sin login) ─────────────────────────────────
import { LayoutMicro } from '@/paginas/LayoutMicro'
import { Inicio } from '@/paginas/Inicio'
import { Intencion } from '@/paginas/Intencion'
import { Aprender } from '@/paginas/Aprender'
import { MisAvisos } from '@/paginas/MisAvisos'

export default function App() {
  const { inicializar, inicializado, usuario } = useAuthStore()
  const { actualizarConteo, sincronizar } = useSyncStore()

  // Restaurar sesión al iniciar
  useEffect(() => {
    inicializar()
  }, [inicializar])

  // Sincronizar al recuperar conexión
  useEffect(() => {
    actualizarConteo()

    const handleOnline = () => sincronizar()
    window.addEventListener('online', handleOnline)
    return () => window.removeEventListener('online', handleOnline)
  }, [sincronizar, actualizarConteo])

  // Splash mientras se inicializa
  if (!inicializado) {
    return (
      <div className="flex items-center justify-center h-screen bg-lombri-verde-oscuro">
        <div className="text-center">
          <div className="text-6xl mb-4">🪱</div>
          <p className="text-white/70 text-sm">Cargando Lombricero...</p>
        </div>
      </div>
    )
  }

  return (
    <Routes>
      {/* ── Pública ──────────────────────────────────────────────────── */}
      <Route element={<AuthLayout />}>
        <Route path="/login" element={
          usuario ? <Navigate to="/" replace /> : <LoginPage />
        } />
      </Route>
      <Route path="/dashboard" element={<DashboardPublico />} />

      {/* ── App microproductor ───────────────────────────────────────── */}
      <Route path="/micro" element={<LayoutMicro />}>
        <Route index element={<Navigate to="/micro/inicio" replace />} />
        <Route path="inicio" element={<Inicio />} />
        <Route path="avisar" element={<Intencion />} />
        <Route path="aprender" element={<Aprender />} />
        <Route path="mis-avisos" element={<MisAvisos />} />
      </Route>

      {/* ── Protegidas ───────────────────────────────────────────────── */}
      <Route element={<ProtectedRoute />}>
        <Route element={<AppLayout />}>

          {/* Raíz: redirige según rol */}
          <Route path="/" element={<RedireccionPorRol />} />

          {/* Perfil — todos los roles */}
          <Route path="/perfil" element={<PerfilPage />} />

          {/* M1 — Productor: reporte y sus unidades */}
          <Route path="/reporte" element={<ReporteWizardPage />} />
          <Route path="/mis-unidades" element={<MisUnidadesPage />} />

          {/* M2 — Técnico/Admin */}
          <Route path="/unidades" element={
            <ProtectedRoute roles={['admin', 'tecnico']}>
              <UnidadesPage />
            </ProtectedRoute>
          } />
          <Route path="/participantes" element={
            <ProtectedRoute roles={['admin', 'tecnico']}>
              <ParticipantesPage />
            </ProtectedRoute>
          } />

          {/* M3 — Técnico/Admin */}
          <Route path="/panel" element={
            <ProtectedRoute roles={['admin', 'tecnico']}>
              <PanelUrgenciaPage />
            </ProtectedRoute>
          } />
          <Route path="/alertas" element={
            <ProtectedRoute roles={['admin', 'tecnico']}>
              <AlertasPage />
            </ProtectedRoute>
          } />
          <Route path="/visitas" element={
            <ProtectedRoute roles={['admin', 'tecnico']}>
              <VisitasPage />
            </ProtectedRoute>
          } />

          {/* M4 — Producción y ventas */}
          <Route path="/produccion" element={
            <ProtectedRoute roles={['admin', 'tecnico']}>
              <ProduccionPage />
            </ProtectedRoute>
          } />

          {/* M5 — Dashboard completo */}
          <Route path="/dashboard/completo" element={
            <DashboardCompletoPage />
          } />

          {/* Admin */}
          <Route path="/admin/usuarios" element={
            <ProtectedRoute roles={['admin']}>
              <UsuariosPage />
            </ProtectedRoute>
          } />

        </Route>
      </Route>

      {/* 404 */}
      <Route path="*" element={<Navigate to="/" replace />} />
    </Routes>
  )
}

/** Redirige al home correcto según el rol del usuario. */
function RedireccionPorRol() {
  const { usuario } = useAuthStore()

  // En APK (Capacitor) no hay backend de login — ir directo al microproductor
  if (!usuario) {
    const esAPK = !!(window as any).Capacitor
    return <Navigate to={esAPK ? '/micro/inicio' : '/login'} replace />
  }

  switch (usuario.rol) {
    case 'admin':
    case 'tecnico':
      return <Navigate to="/panel" replace />
    case 'productor':
      return <Navigate to="/reporte" replace />
    case 'comprador':
      return <Navigate to="/dashboard" replace />
    default:
      return <Navigate to="/login" replace />
  }
}
