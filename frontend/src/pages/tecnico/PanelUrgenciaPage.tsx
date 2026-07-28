/**
 * M3 — Panel de Urgencia del Técnico.
 * Muestra todas las unidades ordenadas por urgencia (rojo primero).
 * Con conteo de alertas activas y últimos indicadores por unidad.
 */
import { useQuery } from '@tanstack/react-query'
import { AlertTriangle, Clock, Phone, Wifi } from 'lucide-react'
import { api } from '@/lib/api'
import { clsx } from 'clsx'

interface UnidadUrgencia {
  id: number
  codigo: string
  nombre_punto: string
  municipio?: string
  semaforo: 'verde' | 'amarillo' | 'rojo'
  dias_sin_reporte: number
  fecha_ultimo_reporte?: string
  responsable_nombre?: string
  responsable_telefono?: string
  alertas_activas: number
  ultimo_olor?: string
  ultima_humedad?: string
}

interface ResumenSemaforos {
  verde: number
  amarillo: number
  rojo: number
  total: number
}

export function PanelUrgenciaPage() {
  const { data: unidades = [], isLoading } = useQuery<UnidadUrgencia[]>({
    queryKey: ['panel-urgencia'],
    queryFn: async () => {
      const { data } = await api.get('/tecnico/panel-urgencia')
      return data
    },
    refetchInterval: 60_000, // Refrescar cada minuto
  })

  const { data: semaforos } = useQuery<ResumenSemaforos>({
    queryKey: ['semaforos'],
    queryFn: async () => {
      const { data } = await api.get('/unidades/semaforos')
      return data
    },
    refetchInterval: 60_000,
  })

  return (
    <div className="p-4">
      <h1 className="text-xl font-bold text-lombri-texto mb-4">Panel de Urgencia</h1>

      {/* Contadores semáforo */}
      {semaforos && (
        <div className="grid grid-cols-3 gap-2 mb-4">
          <div className="card text-center py-3">
            <div className="text-2xl font-bold text-lombri-semaforo-rojo">{semaforos.rojo}</div>
            <div className="text-xs text-lombri-texto-suave">🔴 Urgente</div>
          </div>
          <div className="card text-center py-3">
            <div className="text-2xl font-bold text-lombri-semaforo-amarillo">{semaforos.amarillo}</div>
            <div className="text-xs text-lombri-texto-suave">🟡 Atención</div>
          </div>
          <div className="card text-center py-3">
            <div className="text-2xl font-bold text-lombri-semaforo-verde">{semaforos.verde}</div>
            <div className="text-xs text-lombri-texto-suave">🟢 Activas</div>
          </div>
        </div>
      )}

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map(i => <div key={i} className="skeleton h-32 rounded-2xl" />)}
        </div>
      ) : (
        <div className="space-y-3">
          {unidades.map(u => (
            <UnidadUrgenciaCard key={u.id} unidad={u} />
          ))}
          {unidades.length === 0 && (
            <div className="card text-center py-8 text-lombri-texto-suave">
              <Wifi size={32} className="mx-auto mb-2 text-lombri-semaforo-verde" />
              <p>Todas las unidades están activas ✓</p>
            </div>
          )}
        </div>
      )}
    </div>
  )
}

function UnidadUrgenciaCard({ unidad: u }: { unidad: UnidadUrgencia }) {
  const semColorBorde = {
    rojo: 'border-l-lombri-semaforo-rojo',
    amarillo: 'border-l-lombri-semaforo-amarillo',
    verde: 'border-l-lombri-semaforo-verde',
  }[u.semaforo]

  return (
    <div className={clsx('card border-l-4', semColorBorde)}>
      <div className="flex items-start justify-between mb-2">
        <div className="flex-1">
          <div className="flex items-center gap-2">
            <span className="font-bold text-lombri-texto">{u.codigo}</span>
            {u.alertas_activas > 0 && (
              <span className="bg-red-100 text-red-700 text-xs font-bold px-2 py-0.5 rounded-full flex items-center gap-1">
                <AlertTriangle size={10} />
                {u.alertas_activas}
              </span>
            )}
          </div>
          <p className="text-lombri-texto-suave text-sm">{u.nombre_punto}</p>
          {u.municipio && (
            <p className="text-lombri-texto-suave text-xs">{u.municipio}</p>
          )}
        </div>
        <div className="text-right">
          <SemaforoBadge valor={u.semaforo} />
          <p className="text-xs text-lombri-texto-suave mt-1 flex items-center gap-1 justify-end">
            <Clock size={11} />
            {u.dias_sin_reporte}d sin reporte
          </p>
        </div>
      </div>

      {/* Indicadores rápidos */}
      <div className="flex gap-3 text-xs text-lombri-texto-suave mb-3">
        {u.ultima_humedad && (
          <span>💧 Humedad: <strong>{u.ultima_humedad}</strong></span>
        )}
        {u.ultimo_olor && u.ultimo_olor !== 'sin_olor' && (
          <span className={clsx(
            u.ultimo_olor === 'putrefaccion' && 'text-red-600 font-semibold'
          )}>
            👃 {u.ultimo_olor}
          </span>
        )}
      </div>

      {/* Responsable */}
      {u.responsable_nombre && (
        <div className="flex items-center gap-2 pt-2 border-t border-lombri-borde">
          <span className="text-xs text-lombri-texto-suave flex-1">
            👤 {u.responsable_nombre}
          </span>
          {u.responsable_telefono && (
            <a
              href={`tel:${u.responsable_telefono}`}
              className="flex items-center gap-1 text-lombri-verde text-xs font-medium"
            >
              <Phone size={12} />
              Llamar
            </a>
          )}
        </div>
      )}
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
    verde: '🟢 OK',
    amarillo: '🟡 Atención',
    rojo: '🔴 Urgente',
  }
  return <span className={map[valor] || 'semaforo-verde'}>{labels[valor] || valor}</span>
}
