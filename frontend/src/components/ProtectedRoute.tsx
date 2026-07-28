/**
 * Guard de ruta: redirige a /login si no hay sesión.
 * Opcionalmente restringe por roles.
 */
import { Navigate, Outlet } from 'react-router-dom'
import { useAuthStore, RolUsuario } from '@/stores/authStore'

interface Props {
  roles?: RolUsuario[]
  children?: React.ReactNode
}

export function ProtectedRoute({ roles, children }: Props) {
  const { usuario } = useAuthStore()

  if (!usuario) {
    return <Navigate to="/login" replace />
  }

  if (roles && !roles.includes(usuario.rol)) {
    // Redirigir al home de su rol en vez de un 403
    return <Navigate to="/" replace />
  }

  return children ? <>{children}</> : <Outlet />
}
