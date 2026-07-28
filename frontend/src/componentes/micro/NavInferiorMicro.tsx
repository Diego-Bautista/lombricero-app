import { useLocation, useNavigate } from 'react-router-dom'
import { Home, HandCoins, BookOpen } from 'lucide-react'

const TABS = [
  { path: '/inicio',   label: 'Inicio',   Icon: Home },
  { path: '/avisar',   label: 'Avisar',   Icon: HandCoins },
  { path: '/aprender', label: 'Aprender', Icon: BookOpen },
]

export function NavInferiorMicro() {
  const { pathname } = useLocation()
  const nav = useNavigate()

  return (
    <nav className="fixed bottom-0 left-0 right-0 bg-white border-t-2 border-micro-linea
                    safe-bottom z-40 max-w-lg mx-auto">
      <div className="flex">
        {TABS.map(({ path, label, Icon }) => {
          const activo = pathname.startsWith(path)
          return (
            <button
              key={path}
              onClick={() => nav(path)}
              className={`flex-1 flex flex-col items-center py-3 gap-1 text-xs font-cuerpo font-semibold
                         transition-colors ${activo ? 'text-micro-verde' : 'text-micro-suave'}`}
            >
              <Icon size={24} strokeWidth={activo ? 2.5 : 1.8} />
              {label}
            </button>
          )
        })}
      </div>
    </nav>
  )
}
