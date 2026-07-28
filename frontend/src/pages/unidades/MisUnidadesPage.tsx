/**
 * Mis Unidades — vista del productor.
 * Muestra sus unidades con semáforo, días sin reporte y botón rápido de reporte.
 */
import { useNavigate } from 'react-router-dom'
import { MapPin, Clock, AlertTriangle } from 'lucide-react'
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { clsx } from 'clsx'

interface Unidad {
  id: number
  codigo: string
  nombre_punto: string
  tipo_punto: string
  municipio?: string
  semaforo: 'verde' | 'amarillo' | 'rojo'
  dias_sin_reporte: number
  fecha_ultimo_reporte?: string
}

export function MisUnidadesPage() {
  const navigate = useNavigate()

  const { data: unidades = [], isLoading } = useQuery<Unidad[]>({
    queryKey: ['mis-unidades'],
    queryFn: async () => {
      const { data } = await api.get('/unidades/')
      return data
    },
  })

  if (isLoading) {
    return (
      <div className="p-4 space-y-3">
        {[1, 2, 3].map(i => (
          <div key={i} className="skeleton h-24 rounded-2xl" />
        ))}
      </div>
    )
  }

  if (unidades.length === 0) {
    return (
      <div className="flex flex-col items-center justify-center h-64 p-6 text-center">
        <MapPin size={48} className="text-lombri-texto-suave mb-3" />
        <h3 className="text-lg font-semibold text-lombri-texto">Sin unidades asignadas</h3>
        <p className="text-lombri-texto-suave text-sm mt-1">
          Contacta a tu técnico para que asigne una unidad a tu cuenta.
        </p>
      </div>
    )
  }

  return (
    <div className="p-4">
      <h1 className="text-xl font-bold text-lombri-texto mb-4">Mis Unidades</h1>

      <div className="space-y-3">
        {unidades.map(u => (
          <div key={u.id} className={clsx(
            'card border-l-4',
            u.semaforo === 'rojo' && 'border-l-lombri-semaforo-rojo',
            u.semaforo === 'amarillo' && 'border-l-lombri-semaforo-amarillo',
            u.semaforo === 'verde' && 'border-l-lombri-semaforo-verde',
          )}>
            <div className="flex items-start justify-between mb-2">
              <div>
                <span className="font-bold text-lombri-texto">{u.codigo}</span>
                <p className="text-lombri-texto-suave text-sm">{u.nombre_punto}</p>
                {u.municipio && (
                  <p className="text-lombri-texto-suave text-xs flex items-center gap-1">
                    <MapPin size={11} />
                    {u.municipio}
                  </p>
                )}
              </div>
              <SemaforoBadge valor={u.semaforo} />
            </div>

            <div className="flex items-center gap-2 text-xs text-lombri-texto-suave mb-3">
              <Clock size={12} />
              {u.dias_sin_reporte === 0
                ? 'Reportado hoy'
                : `${u.dias_sin_reporte} día${u.dias_sin_reporte !== 1 ? 's' : ''} sin reporte`
              }
              {u.semaforo === 'rojo' && (
                <span className="flex items-center gap-1 text-lombri-semaforo-rojo font-medium">
                  <AlertTriangle size={11} />
                  Atención requerida
                </span>
              )}
            </div>

            <button
              onClick={() => navigate('/reporte', { state: { unidad_id: u.id } })}
              className="btn-primary w-full text-sm py-2"
            >
              Reportar esta unidad
            </button>
          </div>
        ))}
      </div>
    </div>
  )
}

function SemaforoBadge({ valor }: { valor: string }) {
  const map: Record<string, string> = {
    verde: 'semaforo-verde',
    amarillo: 'semaforo-amarillo',
    rojo: 'semaforo-rojo',
  }
  const labels: Record<string, string> = {
    verde: '🟢 Activa',
    amarillo: '🟡 Atención',
    rojo: '🔴 Urgente',
  }
  return <span className={map[valor] || 'semaforo-verde'}>{labels[valor] || valor}</span>
}
