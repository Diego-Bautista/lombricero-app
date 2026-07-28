/**
 * Página de login: teléfono venezolano + PIN de 6 dígitos.
 * SIN email — por diseño.
 *
 * UX para Venezuela:
 * - Teclado numérico visual grande (fácil en touch)
 * - Validación local antes de enviar (ahorra datos móviles)
 * - Feedback claro de errores de red vs. credenciales
 */
import { useState, useCallback } from 'react'
import { Delete } from 'lucide-react'
import toast from 'react-hot-toast'
import { useAuthStore } from '@/stores/authStore'
import { clsx } from 'clsx'

// Teclas del PIN keypad
const KEYS = ['1', '2', '3', '4', '5', '6', '7', '8', '9', '', '0', '⌫']

export function LoginPage() {
  const { login, cargando } = useAuthStore()

  const [paso, setPaso] = useState<'telefono' | 'pin'>('telefono')
  const [telefono, setTelefono] = useState('')
  const [pin, setPin] = useState('')
  const [error, setError] = useState('')

  const normalizar = (tel: string) => tel.replace(/\D/g, '').replace(/^58/, '0')

  const validarTelefono = (tel: string) => {
    const limpio = normalizar(tel)
    return /^04\d{9}$/.test(limpio)
  }

  const handleTelefonoSubmit = (e: React.FormEvent) => {
    e.preventDefault()
    setError('')
    const limpio = normalizar(telefono)
    if (!validarTelefono(limpio)) {
      setError('Teléfono inválido. Formato: 0412-3456789')
      return
    }
    setTelefono(limpio)
    setPaso('pin')
  }

  const handlePinKey = useCallback((key: string) => {
    if (key === '⌫') {
      setPin(p => p.slice(0, -1))
      return
    }
    if (key === '' || pin.length >= 6) return
    setPin(p => p + key)
  }, [pin])

  const handleLogin = useCallback(async () => {
    if (pin.length !== 6) {
      setError('Ingresa tu PIN de 6 dígitos')
      return
    }
    setError('')
    try {
      await login(telefono, pin)
      // La navegación la maneja App.tsx via el store
    } catch (err) {
      const msg = err instanceof Error ? err.message : 'Error de acceso'
      setError(msg)
      toast.error(msg)
      setPin('') // Limpiar PIN por seguridad
    }
  }, [pin, telefono, login])

  // Auto-enviar al completar 6 dígitos
  const prevPinLength = pin.length
  if (prevPinLength === 6 && !cargando && paso === 'pin') {
    handleLogin()
  }

  return (
    <div className="w-full max-w-sm mx-auto">
      {/* Logo */}
      <div className="text-center mb-8">
        <div className="text-7xl mb-3">🪱</div>
        <h1 className="text-3xl font-bold text-lombri-verde">Lombricero</h1>
        <p className="text-lombri-texto-suave text-sm mt-1">Parroquia El Guayabo, Yaracuy</p>
      </div>

      {paso === 'telefono' ? (
        // ── Paso 1: Teléfono ──────────────────────────────────────────────
        <form onSubmit={handleTelefonoSubmit} className="space-y-4">
          <div>
            <label className="block text-lombri-texto text-sm font-medium mb-2">
              Número de teléfono
            </label>
            <input
              type="tel"
              inputMode="numeric"
              placeholder="0412-3456789"
              value={telefono}
              onChange={e => {
                setTelefono(e.target.value)
                setError('')
              }}
              className={clsx(
                'input-base text-center text-xl tracking-widest',
                error && 'border-lombri-semaforo-rojo'
              )}
              autoFocus
              autoComplete="tel"
            />
            {error && (
              <p className="text-lombri-semaforo-rojo text-sm mt-2 text-center">{error}</p>
            )}
          </div>

          <button
            type="submit"
            className="btn-primary w-full text-lg"
            disabled={!telefono}
          >
            Continuar →
          </button>

          <p className="text-lombri-texto-suave text-xs text-center mt-4">
            El acceso usa número de teléfono + PIN.<br />
            Contacta al administrador si no tienes cuenta.
          </p>
        </form>

      ) : (
        // ── Paso 2: PIN ───────────────────────────────────────────────────
        <div className="space-y-4">
          <div className="text-center">
            <p className="text-lombri-texto-suave text-sm">{telefono}</p>
            <button
              onClick={() => { setPaso('telefono'); setPin(''); setError('') }}
              className="text-lombri-texto-suave text-xs underline"
            >
              cambiar número
            </button>
          </div>

          <h2 className="text-lombri-texto text-center text-lg font-semibold">
            Ingresa tu PIN
          </h2>

          {/* Indicadores del PIN */}
          <div className="flex justify-center gap-3 py-2">
            {Array.from({ length: 6 }).map((_, i) => (
              <div
                key={i}
                className={clsx(
                  'w-4 h-4 rounded-full border-2 transition-all duration-150',
                  i < pin.length
                    ? 'bg-lombri-verde border-lombri-verde scale-110'
                    : 'border-gray-300'
                )}
              />
            ))}
          </div>

          {error && (
            <p className="text-lombri-semaforo-rojo text-sm text-center">{error}</p>
          )}

          {/* Teclado numérico */}
          <div className="grid grid-cols-3 gap-3">
            {KEYS.map((key, idx) => (
              <button
                key={idx}
                onClick={() => handlePinKey(key)}
                disabled={cargando || key === ''}
                className={clsx(
                  key === '' ? 'invisible' : 'pin-key',
                  key === '⌫' && 'bg-red-50 border-red-200',
                  cargando && 'opacity-50'
                )}
                aria-label={key === '⌫' ? 'Borrar' : key}
              >
                {key === '⌫'
                  ? <Delete size={22} className="text-red-500" />
                  : key
                }
              </button>
            ))}
          </div>

          {cargando && (
            <div className="text-center text-lombri-texto-suave text-sm animate-pulse">
              Verificando...
            </div>
          )}
        </div>
      )}
    </div>
  )
}
