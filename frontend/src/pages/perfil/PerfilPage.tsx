/**
 * Perfil del usuario + cambio de PIN.
 * Disponible para todos los roles.
 */
import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { User, Lock, LogOut } from 'lucide-react'
import toast from 'react-hot-toast'
import { useAuthStore } from '@/stores/authStore'

export function PerfilPage() {
  const navigate = useNavigate()
  const { usuario, logout, cambiarPin } = useAuthStore()
  const [mostrarCambioPin, setMostrarCambioPin] = useState(false)
  const [pinActual, setPinActual] = useState('')
  const [pinNuevo, setPinNuevo] = useState('')
  const [pinConfirmar, setPinConfirmar] = useState('')
  const [guardando, setGuardando] = useState(false)

  const handleCambiarPin = async (e: React.FormEvent) => {
    e.preventDefault()
    if (pinNuevo !== pinConfirmar) {
      toast.error('Los PINs nuevos no coinciden')
      return
    }
    if (!/^\d{6}$/.test(pinNuevo)) {
      toast.error('El PIN debe tener exactamente 6 dígitos')
      return
    }
    setGuardando(true)
    try {
      await cambiarPin(pinActual, pinNuevo)
      toast.success('PIN actualizado correctamente')
      setMostrarCambioPin(false)
      setPinActual('')
      setPinNuevo('')
      setPinConfirmar('')
    } catch (err) {
      toast.error(err instanceof Error ? err.message : 'Error al cambiar PIN')
    } finally {
      setGuardando(false)
    }
  }

  const handleLogout = async () => {
    await logout()
    navigate('/login', { replace: true })
  }

  const rolLabels: Record<string, string> = {
    admin: '👑 Administrador',
    tecnico: '🔧 Técnico',
    productor: '🪱 Productor',
    comprador: '🛒 Comprador',
  }

  return (
    <div className="p-4 max-w-sm mx-auto">
      {/* Avatar */}
      <div className="card text-center mb-4">
        <div className="w-16 h-16 bg-lombri-verde rounded-full flex items-center justify-center mx-auto mb-3">
          <User size={32} className="text-white" />
        </div>
        <h2 className="font-bold text-xl text-lombri-texto">{usuario?.nombre}</h2>
        <p className="text-lombri-texto-suave text-sm">{usuario?.telefono}</p>
        <p className="text-sm mt-1">{rolLabels[usuario?.rol || ''] || usuario?.rol}</p>
      </div>

      {/* Cambiar PIN */}
      <div className="card mb-3">
        <button
          onClick={() => setMostrarCambioPin(!mostrarCambioPin)}
          className="w-full flex items-center gap-3 text-left"
        >
          <Lock size={20} className="text-lombri-verde" />
          <span className="font-medium text-lombri-texto">Cambiar PIN</span>
          <span className="ml-auto text-lombri-texto-suave">{mostrarCambioPin ? '▲' : '▼'}</span>
        </button>

        {mostrarCambioPin && (
          <form onSubmit={handleCambiarPin} className="mt-4 space-y-3">
            <input
              type="password"
              inputMode="numeric"
              maxLength={6}
              className="input-base"
              placeholder="PIN actual (6 dígitos)"
              value={pinActual}
              onChange={e => setPinActual(e.target.value.replace(/\D/g, '').slice(0, 6))}
            />
            <input
              type="password"
              inputMode="numeric"
              maxLength={6}
              className="input-base"
              placeholder="Nuevo PIN (6 dígitos)"
              value={pinNuevo}
              onChange={e => setPinNuevo(e.target.value.replace(/\D/g, '').slice(0, 6))}
            />
            <input
              type="password"
              inputMode="numeric"
              maxLength={6}
              className="input-base"
              placeholder="Confirmar nuevo PIN"
              value={pinConfirmar}
              onChange={e => setPinConfirmar(e.target.value.replace(/\D/g, '').slice(0, 6))}
            />
            <button
              type="submit"
              className="btn-primary w-full"
              disabled={guardando || pinActual.length < 6 || pinNuevo.length < 6}
            >
              {guardando ? 'Guardando...' : 'Guardar nuevo PIN'}
            </button>
          </form>
        )}
      </div>

      {/* Cerrar sesión */}
      <button
        onClick={handleLogout}
        className="card w-full flex items-center gap-3 text-lombri-semaforo-rojo font-medium"
      >
        <LogOut size={20} />
        Cerrar sesión
      </button>

      <p className="text-center text-lombri-texto-suave text-xs mt-6">
        Lombricero v1.0.0 · El Guayabo, Yaracuy
      </p>
    </div>
  )
}
