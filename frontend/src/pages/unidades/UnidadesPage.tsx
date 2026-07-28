/**
 * M2 — Gestión de unidades (técnico/admin).
 */
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { MapPin } from 'lucide-react'
import { clsx } from 'clsx'

export function UnidadesPage() {
  const { data: unidades = [], isLoading } = useQuery({
    queryKey: ['unidades-todas'],
    queryFn: async () => {
      const { data } = await api.get('/unidades/?limit=100')
      return data
    },
  })

  return (
    <div className="p-4">
      <div className="flex items-center gap-2 mb-4">
        <MapPin size={20} className="text-lombri-verde" />
        <h1 className="text-xl font-bold text-lombri-texto">Unidades</h1>
        <span className="text-lombri-texto-suave text-sm ml-auto">{unidades.length} total</span>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map(i => <div key={i} className="skeleton h-20 rounded-2xl" />)}
        </div>
      ) : (
        <div className="space-y-2">
          {(unidades as { id: number; codigo: string; nombre_punto: string; municipio?: string; semaforo: string; dias_sin_reporte: number; estado: string }[]).map(u => (
            <div key={u.id} className={clsx(
              'card border-l-4',
              u.semaforo === 'rojo' && 'border-l-lombri-semaforo-rojo',
              u.semaforo === 'amarillo' && 'border-l-lombri-semaforo-amarillo',
              u.semaforo === 'verde' && 'border-l-lombri-semaforo-verde',
            )}>
              <div className="flex justify-between items-center">
                <div>
                  <span className="font-bold text-sm">{u.codigo}</span>
                  <p className="text-lombri-texto-suave text-xs">{u.nombre_punto}</p>
                  {u.municipio && <p className="text-lombri-texto-suave text-xs">{u.municipio}</p>}
                </div>
                <div className="text-right">
                  <div className={clsx(
                    'text-xs font-semibold px-2 py-0.5 rounded-full',
                    u.semaforo === 'verde' ? 'semaforo-verde' :
                    u.semaforo === 'amarillo' ? 'semaforo-amarillo' : 'semaforo-rojo'
                  )}>
                    {u.semaforo}
                  </div>
                  <p className="text-[10px] text-lombri-texto-suave mt-0.5">
                    {u.dias_sin_reporte}d sin reporte
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
