/**
 * M1 — Wizard de Reporte (Módulo principal del participante).
 *
 * 6 pasos tipo chat conversacional:
 *   1. Seleccionar unidad
 *   2. ¿Cuánto alimento pusiste hoy? (kg + tipo)
 *   3. ¿Cómo está la humedad? (seca/óptima/saturada)
 *   4. ¿Hay algún olor? (sin olor/tierra/ácido/putrefacción)
 *   5. ¿Algo más que reportar? (texto libre, opcional)
 *   6. Foto (opcional, comprimida ≤500KB)
 *   → Enviar / Guardar offline
 *
 * Offline-first:
 * - Si hay conexión: envía directo
 * - Si no hay: guarda en IndexedDB, se sincroniza después
 */
import { useState, useRef } from 'react'
import { useNavigate } from 'react-router-dom'
import { Camera, ChevronRight, CheckCircle, Wifi, WifiOff } from 'lucide-react'
import toast from 'react-hot-toast'
import { clsx } from 'clsx'
import { api, comprimirImagen, mensajeError } from '@/lib/api'
import { guardarReportePendiente, generarUUID } from '@/lib/db'
import { useSyncStore } from '@/stores/syncStore'
import { useAuthStore } from '@/stores/authStore'
import { useQuery } from '@tanstack/react-query'

// ── Tipos ──────────────────────────────────────────────────────────────────

type Humedad = 'seca' | 'optima' | 'saturada'
type Olor = 'sin_olor' | 'tierra' | 'acido' | 'putrefaccion'

interface FormState {
  unidad_id: number | null
  kg_alimento: string
  tipo_alimento: string
  humedad: Humedad | null
  olor: Olor | null
  incidencia_texto: string
  foto: File | null
  fotoPreview: string | null
}

// ── Helpers ────────────────────────────────────────────────────────────────

const OPCIONES_HUMEDAD: Array<{ valor: Humedad; emoji: string; label: string; desc: string }> = [
  { valor: 'seca', emoji: '🏜️', label: 'Seca', desc: 'Polvoriento, necesita agua' },
  { valor: 'optima', emoji: '💧', label: 'Óptima', desc: 'Húmedo al tacto — perfecto' },
  { valor: 'saturada', emoji: '🌊', label: 'Saturada', desc: 'Escurre agua, exceso' },
]

const OPCIONES_OLOR: Array<{ valor: Olor; emoji: string; label: string; alerta?: boolean }> = [
  { valor: 'sin_olor', emoji: '✅', label: 'Sin olor' },
  { valor: 'tierra', emoji: '🌱', label: 'Olor a tierra fresca' },
  { valor: 'acido', emoji: '⚠️', label: 'Olor ácido / fermentado', alerta: true },
  { valor: 'putrefaccion', emoji: '🚨', label: 'Olor a putrefacción', alerta: true },
]

// ── Componentes de paso ───────────────────────────────────────────────────

function PasoBurbuja({ texto, isUser = false }: { texto: string; isUser?: boolean }) {
  return (
    <div className={clsx('flex mb-4', isUser ? 'justify-end' : 'justify-start')}>
      {!isUser && <span className="text-2xl mr-2 self-end mb-1">🪱</span>}
      <div className={clsx(
        'max-w-[80%] px-4 py-3 rounded-2xl text-sm leading-relaxed shadow-sm',
        isUser
          ? 'bg-lombri-verde text-white rounded-br-sm'
          : 'bg-white text-lombri-texto border border-lombri-borde rounded-bl-sm'
      )}>
        {texto}
      </div>
    </div>
  )
}

// ── Página principal ──────────────────────────────────────────────────────

export function ReporteWizardPage() {
  const navigate = useNavigate()
  const { usuario } = useAuthStore()
  const { actualizarConteo } = useSyncStore()
  const fileInputRef = useRef<HTMLInputElement>(null)

  const [paso, setPaso] = useState(1)
  const [enviando, setEnviando] = useState(false)
  const [recomendacion, setRecomendacion] = useState<{
    texto: string; fuente: string
  } | null>(null)

  const [form, setForm] = useState<FormState>({
    unidad_id: null,
    kg_alimento: '',
    tipo_alimento: '',
    humedad: null,
    olor: null,
    incidencia_texto: '',
    foto: null,
    fotoPreview: null,
  })

  // Cargar mis unidades
  const { data: unidades, isLoading: cargandoUnidades } = useQuery({
    queryKey: ['mis-unidades'],
    queryFn: async () => {
      const { data } = await api.get('/unidades/')
      return data
    },
  })

  const handleFoto = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    try {
      const comprimida = await comprimirImagen(file)
      const preview = URL.createObjectURL(comprimida)
      setForm(f => ({ ...f, foto: comprimida, fotoPreview: preview }))
      toast.success(`Foto lista (${(comprimida.size / 1024).toFixed(0)} KB)`)
    } catch {
      toast.error('No se pudo procesar la foto')
    }
  }

  const enviarReporte = async () => {
    if (!form.unidad_id || !form.humedad || !form.olor) {
      toast.error('Completa todos los pasos requeridos')
      return
    }

    setEnviando(true)
    const uuid = generarUUID()

    try {
      if (navigator.onLine) {
        // ── Envío directo ──────────────────────────────────────────────
        let foto_url: string | undefined

        // 1. Subir foto si existe
        if (form.foto) {
          const formData = new FormData()
          formData.append('foto', form.foto)
          formData.append('unidad_id', String(form.unidad_id))

          const { data: iaData } = await api.post('/ia/analizar', formData, {
            headers: { 'Content-Type': 'multipart/form-data' },
          })
          foto_url = iaData.foto_url
        }

        // 2. Enviar reporte
        const payload = {
          uuid_cliente: uuid,
          unidad_id: form.unidad_id,
          fecha_reporte: new Date().toISOString(),
          kg_alimento: form.kg_alimento ? parseFloat(form.kg_alimento) : null,
          tipo_alimento: form.tipo_alimento || null,
          humedad: form.humedad,
          olor: form.olor,
          incidencia_texto: form.incidencia_texto || null,
          foto_url: foto_url || null,
        }

        const { data } = await api.post('/reportes/', payload)

        if (data.recomendacion_texto) {
          setRecomendacion({
            texto: data.recomendacion_texto,
            fuente: data.recomendacion_fuente || '',
          })
        }

        toast.success('✅ Reporte enviado correctamente')
        setPaso(7) // Paso de confirmación

      } else {
        // ── Guardar offline ─────────────────────────────────────────────
        await guardarReportePendiente({
          uuid_cliente: uuid,
          unidad_id: form.unidad_id!,
          fecha_reporte: new Date().toISOString(),
          kg_alimento: form.kg_alimento ? parseFloat(form.kg_alimento) : null,
          tipo_alimento: form.tipo_alimento || null,
          humedad: form.humedad,
          olor: form.olor,
          incidencia_texto: form.incidencia_texto || null,
        })
        await actualizarConteo()

        toast.success('💾 Reporte guardado. Se enviará cuando tengas conexión.')
        setPaso(7)
      }

    } catch (error) {
      const msg = mensajeError(error)
      toast.error(msg)

      // Si falla el envío online, guardar offline como respaldo
      try {
        await guardarReportePendiente({
          uuid_cliente: uuid,
          unidad_id: form.unidad_id!,
          fecha_reporte: new Date().toISOString(),
          kg_alimento: form.kg_alimento ? parseFloat(form.kg_alimento) : null,
          tipo_alimento: form.tipo_alimento || null,
          humedad: form.humedad,
          olor: form.olor,
          incidencia_texto: form.incidencia_texto || null,
          ultimo_error: msg,
        })
        await actualizarConteo()
        toast('Guardado como borrador offline por seguridad', { icon: '💾' })
      } catch {
        // Si ni siquiera se puede guardar offline, hay un problema serio
      }
    } finally {
      setEnviando(false)
    }
  }

  // ── PASO 7: Confirmación ────────────────────────────────────────────────
  if (paso === 7) {
    return (
      <div className="flex flex-col items-center justify-center min-h-[70vh] p-6 text-center">
        <CheckCircle size={72} className="text-lombri-semaforo-verde mb-4" />
        <h2 className="text-2xl font-bold text-lombri-texto mb-2">
          ¡Reporte completado!
        </h2>
        <p className="text-lombri-texto-suave mb-6">
          Gracias, {usuario?.nombre?.split(' ')[0]}. Tu reporte ayuda a mantener tus lombrices saludables.
        </p>

        {recomendacion && (
          <div className="card w-full mb-6 text-left bg-lombri-verde-50 border-lombri-verde/30">
            <p className="text-sm font-semibold text-lombri-verde mb-1">💡 Recomendación</p>
            <p className="text-lombri-texto text-sm mb-2">{recomendacion.texto}</p>
            {recomendacion.fuente && (
              <p className="text-lombri-texto-suave text-xs italic">
                Fuente: {recomendacion.fuente}
              </p>
            )}
          </div>
        )}

        <div className="flex gap-3 w-full">
          <button
            className="btn-secondary flex-1"
            onClick={() => {
              setForm({
                unidad_id: null, kg_alimento: '', tipo_alimento: '',
                humedad: null, olor: null, incidencia_texto: '',
                foto: null, fotoPreview: null,
              })
              setPaso(1)
              setRecomendacion(null)
            }}
          >
            Nuevo reporte
          </button>
          <button
            className="btn-primary flex-1"
            onClick={() => navigate('/mis-unidades')}
          >
            Mis unidades
          </button>
        </div>
      </div>
    )
  }

  // ── PASOS 1-6: Wizard ─────────────────────────────────────────────────

  return (
    <div className="flex flex-col h-full">
      {/* Indicador de progreso */}
      <div className="bg-white border-b border-lombri-borde px-4 py-2 flex-shrink-0">
        <div className="flex gap-1">
          {Array.from({ length: 6 }).map((_, i) => (
            <div
              key={i}
              className={clsx(
                'flex-1 h-1.5 rounded-full transition-colors duration-300',
                i < paso ? 'bg-lombri-verde' : 'bg-gray-200'
              )}
            />
          ))}
        </div>
        <p className="text-lombri-texto-suave text-xs mt-1 text-right">
          Paso {paso} de 6
        </p>
      </div>

      {/* Chat */}
      <div className="flex-1 overflow-y-auto p-4 space-y-2">

        {/* ── PASO 1: Unidad ─────────────────────────────────────────── */}
        <PasoBurbuja texto="¡Hola! Vamos a registrar el estado de tu unidad hoy. ¿Qué unidad vas a reportar?" />

        {paso >= 1 && (
          cargandoUnidades ? (
            <div className="skeleton h-12 rounded-xl" />
          ) : (
            <div className="space-y-2">
              {(unidades || []).map((u: { id: number; codigo: string; nombre_punto: string; semaforo: string }) => (
                <button
                  key={u.id}
                  onClick={() => { setForm(f => ({ ...f, unidad_id: u.id })); if (paso === 1) setPaso(2) }}
                  className={clsx(
                    'w-full text-left p-3 rounded-xl border-2 transition-all',
                    form.unidad_id === u.id
                      ? 'border-lombri-verde bg-lombri-verde-50'
                      : 'border-lombri-borde bg-white'
                  )}
                >
                  <div className="flex items-center justify-between">
                    <div>
                      <span className="font-semibold text-sm">{u.codigo}</span>
                      <span className="text-lombri-texto-suave text-xs ml-2">{u.nombre_punto}</span>
                    </div>
                    <SemaforoBadge valor={u.semaforo} />
                  </div>
                </button>
              ))}
            </div>
          )
        )}

        {/* ── PASO 2: Alimento ───────────────────────────────────────── */}
        {paso >= 2 && (
          <>
            <PasoBurbuja texto="¿Cuánto alimento incorporaste hoy a la unidad? (puedes dejar en 0 si no pusiste)" />
            <div className="flex gap-2">
              <input
                type="number"
                inputMode="decimal"
                placeholder="0.0 kg"
                value={form.kg_alimento}
                onChange={e => setForm(f => ({ ...f, kg_alimento: e.target.value }))}
                className="input-base flex-1"
                min="0"
                step="0.5"
              />
              <button
                onClick={() => setPaso(3)}
                className="btn-primary px-4"
                disabled={!form.kg_alimento && form.kg_alimento !== '0'}
              >
                <ChevronRight size={20} />
              </button>
            </div>
          </>
        )}

        {/* ── PASO 3: Humedad ────────────────────────────────────────── */}
        {paso >= 3 && (
          <>
            <PasoBurbuja texto="¿Cómo está la humedad del sustrato hoy?" />
            <div className="grid grid-cols-3 gap-2">
              {OPCIONES_HUMEDAD.map(op => (
                <button
                  key={op.valor}
                  onClick={() => {
                    setForm(f => ({ ...f, humedad: op.valor }))
                    if (paso === 3) setPaso(4)
                  }}
                  className={clsx(
                    'flex flex-col items-center p-3 rounded-xl border-2 transition-all text-center',
                    form.humedad === op.valor
                      ? 'border-lombri-verde bg-lombri-verde-50'
                      : 'border-lombri-borde bg-white'
                  )}
                >
                  <span className="text-3xl mb-1">{op.emoji}</span>
                  <span className="text-xs font-semibold">{op.label}</span>
                  <span className="text-[10px] text-lombri-texto-suave leading-tight">{op.desc}</span>
                </button>
              ))}
            </div>
          </>
        )}

        {/* ── PASO 4: Olor ───────────────────────────────────────────── */}
        {paso >= 4 && (
          <>
            <PasoBurbuja texto="¿Detectas algún olor al revisar la unidad?" />
            <div className="space-y-2">
              {OPCIONES_OLOR.map(op => (
                <button
                  key={op.valor}
                  onClick={() => {
                    setForm(f => ({ ...f, olor: op.valor }))
                    if (paso === 4) setPaso(5)
                  }}
                  className={clsx(
                    'w-full flex items-center gap-3 p-3 rounded-xl border-2 transition-all text-left',
                    form.olor === op.valor
                      ? 'border-lombri-verde bg-lombri-verde-50'
                      : op.alerta
                      ? 'border-red-200 bg-red-50'
                      : 'border-lombri-borde bg-white'
                  )}
                >
                  <span className="text-2xl">{op.emoji}</span>
                  <span className="text-sm font-medium">{op.label}</span>
                </button>
              ))}
            </div>
          </>
        )}

        {/* ── PASO 5: Incidencias ────────────────────────────────────── */}
        {paso >= 5 && (
          <>
            <PasoBurbuja texto="¿Hay algo más que quieras reportar? (moscas, plagas, colores raros, etc.) — opcional" />
            <div className="flex gap-2">
              <textarea
                placeholder="Escribe aquí si hay algo inusual... (opcional)"
                value={form.incidencia_texto}
                onChange={e => setForm(f => ({ ...f, incidencia_texto: e.target.value }))}
                className="input-base flex-1 resize-none"
                rows={2}
              />
              <button
                onClick={() => setPaso(6)}
                className="btn-primary px-4 self-end"
              >
                <ChevronRight size={20} />
              </button>
            </div>
          </>
        )}

        {/* ── PASO 6: Foto ───────────────────────────────────────────── */}
        {paso >= 6 && (
          <>
            <PasoBurbuja texto="¿Puedes sacarle una foto a tus lombrices? (opcional — ayuda al análisis)" />

            <input
              ref={fileInputRef}
              type="file"
              accept="image/jpeg,image/png,image/webp"
              onChange={handleFoto}
              className="hidden"
              capture="environment"
            />

            {form.fotoPreview ? (
              <div className="relative">
                <img
                  src={form.fotoPreview}
                  alt="Foto de la unidad"
                  className="w-full h-40 object-cover rounded-xl border border-lombri-borde"
                />
                <button
                  onClick={() => setForm(f => ({ ...f, foto: null, fotoPreview: null }))}
                  className="absolute top-2 right-2 bg-white rounded-full p-1 shadow"
                >
                  ✕
                </button>
              </div>
            ) : (
              <button
                onClick={() => fileInputRef.current?.click()}
                className="w-full flex items-center justify-center gap-2 p-4 border-2 border-dashed border-lombri-verde/40 rounded-xl text-lombri-verde bg-lombri-verde-50 active:scale-95 transition-transform"
              >
                <Camera size={22} />
                <span className="font-medium">Tomar foto (se comprime a ≤500KB)</span>
              </button>
            )}

            {/* Botón final de envío */}
            <button
              onClick={enviarReporte}
              disabled={enviando}
              className={clsx(
                'btn-primary w-full text-lg mt-2 flex items-center justify-center gap-2',
                enviando && 'opacity-70'
              )}
            >
              {enviando ? (
                <span className="animate-pulse">Enviando...</span>
              ) : (
                <>
                  {navigator.onLine
                    ? <Wifi size={18} />
                    : <WifiOff size={18} />
                  }
                  {navigator.onLine ? 'Enviar reporte' : 'Guardar offline'}
                </>
              )}
            </button>
          </>
        )}

      </div>
    </div>
  )
}

function SemaforoBadge({ valor }: { valor: string }) {
  const clases: Record<string, string> = {
    verde: 'semaforo-verde',
    amarillo: 'semaforo-amarillo',
    rojo: 'semaforo-rojo',
  }
  const emojis: Record<string, string> = {
    verde: '🟢', amarillo: '🟡', rojo: '🔴'
  }
  return (
    <span className={clases[valor] || 'semaforo-verde'}>
      {emojis[valor] || '⚪'} {valor}
    </span>
  )
}
