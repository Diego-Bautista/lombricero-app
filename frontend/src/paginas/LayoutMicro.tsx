import { Outlet } from 'react-router-dom'
import { NavInferiorMicro } from '@/componentes/micro/NavInferiorMicro'
import { ErrorBoundaryMicro } from '@/componentes/micro/ErrorBoundaryMicro'
import { useEffect, useState } from 'react'

export function LayoutMicro() {
  const [offline, setOffline] = useState(!navigator.onLine)

  useEffect(() => {
    const on = () => setOffline(false)
    const off = () => setOffline(true)
    window.addEventListener('online', on)
    window.addEventListener('offline', off)
    return () => { window.removeEventListener('online', on); window.removeEventListener('offline', off) }
  }, [])

  return (
    <div className="min-h-screen bg-micro-crema font-cuerpo max-w-lg mx-auto">
      {offline && (
        <div className="fixed top-0 left-0 right-0 z-50 bg-amber-400 text-micro-tinta
                        text-center text-sm py-2 font-semibold max-w-lg mx-auto">
          ⏳ Sin señal — tus avisos se guardan y envían cuando vuelva la conexión
        </div>
      )}
      <main className={`pb-24 ${offline ? 'pt-10' : ''}`}>
        <ErrorBoundaryMicro>
          <Outlet />
        </ErrorBoundaryMicro>
      </main>
      <NavInferiorMicro />
    </div>
  )
}
