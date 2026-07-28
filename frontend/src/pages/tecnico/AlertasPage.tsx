/**
 * M3 — Alertas activas.
 */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api, mensajeError } from '@/lib/api'
import { Bell, CheckCircle } from 'lucide-react'
import toast from 'react-hot-toast'
import { clsx } from 'clsx'

interface Alerta {
  id: number
  tipo: string
  nivel: 'info' | 'advertencia' | 'critica'
  mensaje: string
  estado: 'activa' | 'atendida' | 'ignorada'
  unidad_codigo: string
  unidad_nombre: string
  fecha_generacion: string
}

export function AlertasPage() {
  const qc = useQueryClient()
  const [notasModal, setNotasModal] = useState<{ id: number; accion: 'atendida' | 'ignorada' } | null>(null)
  const [notas, setNotas] = useState('')

  const { data: alertas = [], isLoading } = useQuery<Alerta[]>({
    queryKey: ['alertas', 'activa'],
    queryFn: async () => {
      const { data } = await api.get('/tecnico/alertas?estado=activa')
      return data
    },
  })

  const atender = useMutation({
    mutationFn: async ({ id, estado, notas }: { id: number; estado: string; notas?: string }) => {
      const { data } = await api.patch(`/tecnico/alertas/${id}`, { estado, notas_atencion: notas })
      return data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['alertas'] })
      toast.success('Alerta actualizada')
      setNotasModal(null)
      setNotas('')
    },
    onError: err => toast.error(mensajeError(err)),
  })

  const nivelColor: Record<string, string> = {
    critica: 'border-l-red-500 bg-red-50',
    advertencia: 'border-l-yellow-500 bg-yellow-50',
    info: 'border-l-blue-500 bg-blue-50',
  }

  return (
    <div className="p-4">
      <div className="flex items-center gap-2 mb-4">
        <Bell size={20} className="text-lombri-verde" />
        <h1 className="text-xl font-bold text-lombri-texto">Alertas Activas</h1>
        {alertas.length > 0 && (
          <span className="bg-red-100 text-red-700 text-xs font-bold px-2 py-0.5 rounded-full">
            {alertas.length}
          </span>
        )}
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map(i => <div key={i} className="skeleton h-24 rounded-2xl" />)}
        </div>
      ) : alertas.length === 0 ? (
        <div className="card text-center py-8">
          <CheckCircle size={40} className="mx-auto text-lombri-semaforo-verde mb-2" />
          <p className="text-lombri-texto font-semibold">Sin alertas activas</p>
          <p className="text-lombri-texto-suave text-sm">Todas las unidades están bajo control ✓</p>
        </div>
      ) : (
        <div className="space-y-3">
          {alertas.map(a => (
            <div key={a.id} className={clsx('card border-l-4', nivelColor[a.nivel] || 'border-l-gray-300')}>
              <div className="flex items-start justify-between mb-1">
                <div>
                  <span className="font-bold text-sm">{a.unidad_codigo}</span>
                  <span className="text-lombri-texto-suave text-xs ml-2">{a.unidad_nombre}</span>
                </div>
                <span className={clsx(
                  'text-xs font-bold px-2 py-0.5 rounded-full',
                  a.nivel === 'critica' ? 'bg-red-100 text-red-700' : 'bg-yellow-100 text-yellow-700'
                )}>
                  {a.nivel}
                </span>
              </div>
              <p className="text-sm text-lombri-texto mb-2">{a.mensaje}</p>
              <p className="text-xs text-lombri-texto-suave mb-3">
                {new Date(a.fecha_generacion).toLocaleString('es-VE')}
              </p>
              <div className="flex gap-2">
                <button
                  onClick={() => setNotasModal({ id: a.id, accion: 'atendida' })}
                  className="btn-primary text-xs py-2 flex-1"
                >
                  ✓ Atendida
                </button>
                <button
                  onClick={() => atender.mutate({ id: a.id, estado: 'ignorada' })}
                  className="btn-secondary text-xs py-2 flex-1"
                >
                  Ignorar
                </button>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal de notas */}
      {notasModal && (
        <div className="fixed inset-0 bg-black/60 flex items-end justify-center z-50 p-4">
          <div className="bg-white rounded-2xl w-full max-w-sm p-5">
            <h3 className="font-bold mb-3">Notas de atención (opcional)</h3>
            <textarea
              className="input-base resize-none mb-3"
              rows={3}
              placeholder="¿Qué acción tomaste?"
              value={notas}
              onChange={e => setNotas(e.target.value)}
            />
            <div className="flex gap-2">
              <button className="btn-secondary flex-1" onClick={() => setNotasModal(null)}>
                Cancelar
              </button>
              <button
                className="btn-primary flex-1"
                onClick={() => atender.mutate({
                  id: notasModal.id,
                  estado: notasModal.accion,
                  notas,
                })}
              >
                Confirmar
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}
