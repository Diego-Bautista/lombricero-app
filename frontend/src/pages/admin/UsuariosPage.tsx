/**
 * Admin — Gestión de usuarios.
 */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { api, mensajeError } from '@/lib/api'
import { Users, Plus, RefreshCw } from 'lucide-react'
import toast from 'react-hot-toast'

export function UsuariosPage() {
  const qc = useQueryClient()
  const [pinGenerado, setPinGenerado] = useState<{ nombre: string; pin: string } | null>(null)
  const [mostrarForm, setMostrarForm] = useState(false)
  const [form, setForm] = useState({ nombre: '', telefono: '', rol: 'productor' as string })

  const { data: usuarios = [], isLoading } = useQuery({
    queryKey: ['usuarios'],
    queryFn: async () => {
      const { data } = await api.get('/participantes/usuarios')
      return data
    },
  })

  const crearUsuario = useMutation({
    mutationFn: async () => {
      const { data } = await api.post('/participantes/', {
        nombre: form.nombre,
        telefono: form.telefono,
      })
      return data
    },
    onSuccess: (data) => {
      qc.invalidateQueries({ queryKey: ['usuarios'] })
      setPinGenerado({ nombre: data.nombre, pin: data.pin_inicial })
      setMostrarForm(false)
      setForm({ nombre: '', telefono: '', rol: 'productor' })
    },
    onError: err => toast.error(mensajeError(err)),
  })

  const resetPin = useMutation({
    mutationFn: async (usuarioId: number) => {
      const { data } = await api.post(`/participantes/usuarios/${usuarioId}/reset-pin`)
      return data
    },
    onSuccess: (data) => {
      setPinGenerado({ nombre: data.usuario.nombre, pin: data.pin_inicial })
    },
    onError: err => toast.error(mensajeError(err)),
  })

  return (
    <div className="p-4">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center gap-2">
          <Users size={20} className="text-lombri-verde" />
          <h1 className="text-xl font-bold">Usuarios</h1>
        </div>
        <button
          onClick={() => setMostrarForm(!mostrarForm)}
          className="btn-primary py-2 px-3 flex items-center gap-1 text-sm"
        >
          <Plus size={16} />
          Nuevo participante
        </button>
      </div>

      {/* Formulario */}
      {mostrarForm && (
        <div className="card mb-4 space-y-3">
          <h3 className="font-semibold">Nuevo participante</h3>
          <input
            type="text"
            className="input-base"
            placeholder="Nombre completo"
            value={form.nombre}
            onChange={e => setForm(f => ({ ...f, nombre: e.target.value }))}
          />
          <input
            type="tel"
            className="input-base"
            placeholder="04XX-XXXXXXX"
            value={form.telefono}
            onChange={e => setForm(f => ({ ...f, telefono: e.target.value }))}
          />
          <div className="flex gap-2">
            <button className="btn-secondary flex-1" onClick={() => setMostrarForm(false)}>
              Cancelar
            </button>
            <button
              className="btn-primary flex-1"
              onClick={() => crearUsuario.mutate()}
              disabled={!form.nombre || !form.telefono || crearUsuario.isPending}
            >
              Crear
            </button>
          </div>
        </div>
      )}

      {/* Modal PIN generado */}
      {pinGenerado && (
        <div className="fixed inset-0 bg-black/60 flex items-center justify-center z-50 p-4">
          <div className="bg-white rounded-2xl p-6 w-full max-w-sm text-center">
            <div className="text-4xl mb-3">🔐</div>
            <h3 className="font-bold text-lg mb-1">PIN generado</h3>
            <p className="text-lombri-texto-suave text-sm mb-4">Para {pinGenerado.nombre}</p>
            <div className="bg-lombri-verde text-white text-4xl font-bold tracking-[0.5em] py-4 rounded-xl mb-4">
              {pinGenerado.pin}
            </div>
            <p className="text-xs text-lombri-texto-suave mb-4">
              ⚠️ Entrega este PIN personalmente. El sistema NO lo almacena en texto plano.
              El participante debe cambiarlo en su primer acceso.
            </p>
            <button className="btn-primary w-full" onClick={() => setPinGenerado(null)}>
              Entendido, ya lo entregué
            </button>
          </div>
        </div>
      )}

      {/* Lista */}
      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map(i => <div key={i} className="skeleton h-16 rounded-2xl" />)}
        </div>
      ) : (
        <div className="space-y-2">
          {(usuarios as { id: number; nombre: string; telefono: string; rol: string; activo: boolean }[]).map(u => (
            <div key={u.id} className="card flex items-center gap-3">
              <div className="flex-1">
                <p className="font-semibold text-sm">{u.nombre}</p>
                <p className="text-lombri-texto-suave text-xs">{u.telefono} · {u.rol}</p>
              </div>
              <div className="flex items-center gap-2">
                <span className={`text-xs px-2 py-0.5 rounded-full ${
                  u.activo ? 'semaforo-verde' : 'bg-gray-100 text-gray-500'
                }`}>
                  {u.activo ? 'activo' : 'inactivo'}
                </span>
                <button
                  onClick={() => resetPin.mutate(u.id)}
                  className="text-lombri-texto-suave p-1.5 rounded-lg hover:bg-gray-100"
                  title="Resetear PIN"
                >
                  <RefreshCw size={14} />
                </button>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
