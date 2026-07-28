/**
 * M3 — Registro y listado de visitas técnicas.
 */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api, mensajeError } from '@/lib/api'
import { ClipboardList, Plus } from 'lucide-react'
import toast from 'react-hot-toast'

interface Visita {
  id: number
  unidad_codigo: string
  unidad_nombre: string
  tecnico_nombre: string
  fecha_visita: string
  puntuacion_cumplimiento?: number
  observaciones?: string
  proxima_visita_fecha?: string
}

export function VisitasPage() {
  const qc = useQueryClient()
  const [mostrarForm, setMostrarForm] = useState(false)
  const [form, setForm] = useState({
    unidad_id: '',
    fecha_visita: new Date().toISOString().split('T')[0],
    puntuacion_cumplimiento: '',
    observaciones: '',
    proxima_visita_fecha: '',
  })

  const { data: visitas = [], isLoading } = useQuery<Visita[]>({
    queryKey: ['visitas'],
    queryFn: async () => {
      const { data } = await api.get('/tecnico/visitas?limit=30')
      return data
    },
  })

  const { data: unidades = [] } = useQuery({
    queryKey: ['unidades-selector'],
    queryFn: async () => {
      const { data } = await api.get('/unidades/?limit=100')
      return data
    },
  })

  const crearVisita = useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/tecnico/visitas', {
        unidad_id: parseInt(form.unidad_id),
        fecha_visita: form.fecha_visita,
        puntuacion_cumplimiento: form.puntuacion_cumplimiento ? parseInt(form.puntuacion_cumplimiento) : null,
        observaciones: form.observaciones || null,
        proxima_visita_fecha: form.proxima_visita_fecha || null,
      })
      return data
    },
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['visitas'] })
      toast.success('Visita registrada')
      setMostrarForm(false)
    },
    onError: err => toast.error(mensajeError(err)),
  })

  return (
    <div className="p-4">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <ClipboardList size={20} className="text-lombri-verde" />
          <h1 className="text-xl font-bold text-lombri-texto">Visitas</h1>
        </div>
        <button
          onClick={() => setMostrarForm(!mostrarForm)}
          className="btn-primary py-2 px-3 flex items-center gap-1 text-sm"
        >
          <Plus size={16} />
          Nueva
        </button>
      </div>

      {/* Formulario nueva visita */}
      {mostrarForm && (
        <div className="card mb-4 space-y-3">
          <h3 className="font-semibold">Registrar visita</h3>
          <select
            className="input-base"
            value={form.unidad_id}
            onChange={e => setForm(f => ({ ...f, unidad_id: e.target.value }))}
          >
            <option value="">Seleccionar unidad...</option>
            {(unidades as { id: number; codigo: string; nombre_punto: string }[]).map(u => (
              <option key={u.id} value={u.id}>{u.codigo} — {u.nombre_punto}</option>
            ))}
          </select>
          <input
            type="date"
            className="input-base"
            value={form.fecha_visita}
            onChange={e => setForm(f => ({ ...f, fecha_visita: e.target.value }))}
          />
          <div>
            <label className="text-sm text-lombri-texto-suave block mb-1">
              Puntuación cumplimiento (0-100)
            </label>
            <input
              type="number"
              className="input-base"
              placeholder="Ej: 75"
              min="0"
              max="100"
              value={form.puntuacion_cumplimiento}
              onChange={e => setForm(f => ({ ...f, puntuacion_cumplimiento: e.target.value }))}
            />
          </div>
          <textarea
            className="input-base resize-none"
            rows={2}
            placeholder="Observaciones..."
            value={form.observaciones}
            onChange={e => setForm(f => ({ ...f, observaciones: e.target.value }))}
          />
          <div>
            <label className="text-sm text-lombri-texto-suave block mb-1">
              Próxima visita programada
            </label>
            <input
              type="date"
              className="input-base"
              value={form.proxima_visita_fecha}
              onChange={e => setForm(f => ({ ...f, proxima_visita_fecha: e.target.value }))}
            />
          </div>
          <div className="flex gap-2">
            <button className="btn-secondary flex-1" onClick={() => setMostrarForm(false)}>
              Cancelar
            </button>
            <button
              className="btn-primary flex-1"
              onClick={() => crearVisita.mutate()}
              disabled={!form.unidad_id || !form.fecha_visita || crearVisita.isPending}
            >
              {crearVisita.isPending ? 'Guardando...' : 'Guardar visita'}
            </button>
          </div>
        </div>
      )}

      {/* Lista */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map(i => <div key={i} className="skeleton h-24 rounded-2xl" />)}
        </div>
      ) : (
        <div className="space-y-3">
          {visitas.map(v => (
            <div key={v.id} className="card">
              <div className="flex justify-between items-start mb-1">
                <div>
                  <span className="font-bold text-sm">{v.unidad_codigo}</span>
                  <span className="text-lombri-texto-suave text-xs ml-2">{v.unidad_nombre}</span>
                </div>
                {v.puntuacion_cumplimiento != null && (
                  <span className={`text-xs font-bold px-2 py-0.5 rounded-full ${
                    v.puntuacion_cumplimiento >= 80 ? 'bg-green-100 text-green-700' :
                    v.puntuacion_cumplimiento >= 50 ? 'bg-yellow-100 text-yellow-700' :
                    'bg-red-100 text-red-700'
                  }`}>
                    {v.puntuacion_cumplimiento}/100
                  </span>
                )}
              </div>
              <p className="text-xs text-lombri-texto-suave">
                📅 {new Date(v.fecha_visita).toLocaleDateString('es-VE')}
                {v.proxima_visita_fecha && (
                  <span className="ml-2">
                    · Próxima: {new Date(v.proxima_visita_fecha).toLocaleDateString('es-VE')}
                  </span>
                )}
              </p>
              {v.observaciones && (
                <p className="text-sm text-lombri-texto mt-2">{v.observaciones}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
