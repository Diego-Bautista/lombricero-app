/**
 * Layout principal de la app (post-login).
 *
 * Estructura:
 *   - Header con logo, nombre y badge de pendientes offline
 *   - Outlet (contenido de la página)
 *   - BottomNav (navegación por tabs, como app nativa)
 *
 * El BottomNav varía según el rol del usuario.
 */
import { Outlet } from 'react-router-dom'
import { useEffect, useState } from 'react'
import { BottomNav } from '@/components/layouts/BottomNav'
import { useSyncStore } from '@/stores/syncStore'

export function AppLayout() {
  const { pendientes } = useSyncStore()
  const [isOffline, setIsOffline] = useState(!navigator.onLine)

  useEffect(() => {
    const setOnline = () => setIsOffline(false)
    const setOffline = () => setIsOffline(true)
    window.addEventListener('online', setOnline)
    window.addEventListener('offline', setOffline)
    return () => {
      window.removeEventListener('online', setOnline)
      window.removeEventListener('offline', setOffline)
    }
  }, [])

  return (
    <div className="flex flex-col h-full bg-lombri-fondo">
      {/* Banner offline */}
      {isOffline && (
        <div className="offline-banner">
          📵 Sin conexión — Los reportes se guardarán y sincronizarán cuando vuelvas a conectarte
        </div>
      )}

      {/* Header */}
      <header className="bg-lombri-verde text-white px-4 py-3 flex items-center justify-between safe-top shadow-md flex-shrink-0">
        <div className="flex items-center gap-2">
          <span className="text-2xl">🪱</span>
          <span className="font-bold text-lg tracking-tight">Lombricero</span>
        </div>
        <div className="flex items-center gap-3">
          {pendientes > 0 && (
            <span className="bg-yellow-400 text-black text-xs font-bold px-2 py-0.5 rounded-full">
              {pendientes} pendiente{pendientes !== 1 ? 's' : ''}
            </span>
          )}
        </div>
      </header>

      {/* Contenido de la página */}
      <main className="flex-1 overflow-y-auto">
        <Outlet />
      </main>

      {/* Navegación inferior */}
      <BottomNav />
    </div>
  )
}
