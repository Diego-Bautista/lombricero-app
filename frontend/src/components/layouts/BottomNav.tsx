/**
 * Navegación inferior tipo app móvil nativa.
 * Los tabs varían según el rol del usuario.
 */
import { NavLink } from 'react-router-dom'
import { Home, ClipboardList, Bell, Package, BarChart3, Users, MapPin, User } from 'lucide-react'
import { useAuthStore } from '@/stores/authStore'
import { clsx } from 'clsx'

interface NavItem {
  to: string
  icon: React.ReactNode
  label: string
}

export function BottomNav() {
  const { usuario } = useAuthStore()
  if (!usuario) return null

  const navItems: NavItem[] = (() => {
    switch (usuario.rol) {
      case 'productor':
        return [
          { to: '/reporte', icon: <ClipboardList size={22} />, label: 'Reportar' },
          { to: '/mis-unidades', icon: <MapPin size={22} />, label: 'Mis Unidades' },
          { to: '/dashboard', icon: <BarChart3 size={22} />, label: 'Impacto' },
          { to: '/perfil', icon: <User size={22} />, label: 'Perfil' },
        ]
      case 'tecnico':
        return [
          { to: '/panel', icon: <Home size={22} />, label: 'Panel' },
          { to: '/alertas', icon: <Bell size={22} />, label: 'Alertas' },
          { to: '/visitas', icon: <ClipboardList size={22} />, label: 'Visitas' },
          { to: '/unidades', icon: <MapPin size={22} />, label: 'Unidades' },
          { to: '/perfil', icon: <User size={22} />, label: 'Perfil' },
        ]
      case 'admin':
        return [
          { to: '/panel', icon: <Home size={22} />, label: 'Panel' },
          { to: '/alertas', icon: <Bell size={22} />, label: 'Alertas' },
          { to: '/produccion', icon: <Package size={22} />, label: 'Producción' },
          { to: '/participantes', icon: <Users size={22} />, label: 'Equipo' },
          { to: '/perfil', icon: <User size={22} />, label: 'Perfil' },
        ]
      case 'comprador':
        return [
          { to: '/dashboard', icon: <BarChart3 size={22} />, label: 'Impacto' },
          { to: '/perfil', icon: <User size={22} />, label: 'Perfil' },
        ]
      default:
        return []
    }
  })()

  return (
    <nav className="bg-white border-t border-lombri-borde safe-bottom flex-shrink-0">
      <div className="flex">
        {navItems.map(item => (
          <NavLink
            key={item.to}
            to={item.to}
            className={({ isActive }) =>
              clsx(
                'flex-1 flex flex-col items-center justify-center py-2 gap-0.5 min-h-touch transition-colors duration-150',
                isActive
                  ? 'text-lombri-verde'
                  : 'text-lombri-texto-suave hover:text-lombri-verde'
              )
            }
          >
            {item.icon}
            <span className="text-[10px] font-medium leading-none">{item.label}</span>
          </NavLink>
        ))}
      </div>
    </nav>
  )
}
