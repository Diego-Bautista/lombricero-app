import { useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { SelectorCantidad } from '@/componentes/micro/SelectorCantidad'
import { guardarRegistroCama, generarUUID, obtenerRegistrosCamaPendientes, marcarRegistroCamaEnviada, type RegistroCama } from '@/lib/idb-micro'
import { ChevronLeft, CheckCircle, Droplets, Thermometer, FlaskConical, Leaf, Trash2, Waves } from 'lucide-react'

type Humedad = 'seca' | 'bien' | 'mojada'

function hoy(): string {
  return new Date().toISOString().slice(0, 10)
}

function formatFecha(iso: string): string {
  const [y, m, d] = iso.split('-')
  return `${d}/${m}/${y}`
}

function ajustarFecha(iso: string, dias: number): string {
  const d = new Date(iso + 'T12:00:00')
  d.setDate(d.getDate() + dias)
  return d.toISOString().slice(0, 10)
}

export function RegistrarCama() {
  const nav = useNavigate()
  const [listo, setListo] = useState(false)

  const [nombre, setNombre] = useState('Cama 1')
  const [nombreCustom, setNombreCustom] = useState(false)
  const [fecha, setFecha] = useState(hoy())
  const [biomasa, setBiomasa] = useState(500)
  const [humedad, setHumedad] = useState<Humedad>('bien')
  const [temp, setTemp] = useState(22)
  const [ph, setPh] = useState(7)
  const [alimento, setAlimento] = useState(500)
  const [abono, setAbono] = useState(0)
  const [lixiviado, setLixiviado] = useState(0)

  const guardar = async () => {
    const reg: Omit<RegistroCama, 'creado_en' | 'estado'> = {
      uuid: generarUUID(),
      nombre,
      fecha,
      biomasa_g: biomasa,
      humedad,
      temperatura_c: temp,
      ph,
      alimento_g: alimento,
      abono_kg: abono,
      lixiviado_l: lixiviado,
    }
    await guardarRegistroCama(reg)
    setListo(true)

    const backendUrl = import.meta.env.VITE_BACKEND_URL ?? ''
    if (navigator.onLine && backendUrl) {
      try {
        const pendientes = await obtenerRegistrosCamaPendientes()
        await Promise.allSettled(pendientes.map(async r => {
          const res = await fetch(`${backendUrl}/api/micro/registros-cama/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(r),
          })
          if (res.ok) await marcarRegistroCamaEnviada(r.uuid)
        }))
      } catch {
        // Silencioso — el dato ya quedó guardado localmente
      }
    }
  }

  if (listo) return (
    <div className="min-h-screen bg-micro-crema flex flex-col">
      <div className="bg-micro-verde px-5 pt-10 pb-6 text-white">
        <h1 className="font-titulo font-bold text-2xl">¡Registro guardado!</h1>
      </div>
      <div className="flex-1 flex flex-col items-center justify-center px-6 gap-5">
        <CheckCircle size={72} className="text-micro-verde" />
        <p className="font-titulo font-bold text-micro-tinta text-xl text-center">
          Los datos de tu cama quedaron guardados
        </p>
        <p className="text-micro-suave text-sm text-center">
          {formatFecha(fecha)} · Biomasa {biomasa}g · pH {ph} · {temp}°C
        </p>
        <button
          onClick={() => { setListo(false); setNombre('Cama 1'); setNombreCustom(false); setFecha(hoy()); setBiomasa(500); setAlimento(500); setAbono(0); setLixiviado(0); setTemp(22); setPh(7); setHumedad('bien') }}
          className="w-full bg-micro-verde text-white font-titulo font-bold text-lg py-4 rounded-2xl active:scale-95 transition-transform"
        >
          Registrar otra cama
        </button>
        <button
          onClick={() => nav('/avisar')}
          className="w-full py-4 rounded-2xl border-2 border-micro-linea text-micro-suave font-semibold active:scale-95 transition-transform"
        >
          Volver
        </button>
      </div>
    </div>
  )

  return (
    <div className="min-h-screen bg-micro-crema">
      {/* Header */}
      <div className="bg-micro-verde px-5 pt-10 pb-6 text-white">
        <button onClick={() => nav('/avisar')} className="flex items-center gap-1 text-white/70 text-sm mb-4 py-2 pr-4">
          <ChevronLeft size={18} /> Atrás
        </button>
        <img src="/logo.svg" alt="Lombricero" className="w-14 h-14 mb-2" />
        <h1 className="font-titulo font-bold text-2xl leading-tight">Datos de mi cama</h1>
        <p className="text-white/70 text-sm mt-1">Registra cómo está tu cama hoy</p>
      </div>

      <div className="px-4 py-5 space-y-4">

        {/* NOMBRE DE LA CAMA */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide mb-3">¿Cuál cama es?</p>
          <div className="grid grid-cols-4 gap-2 mb-3">
            {['Cama 1', 'Cama 2', 'Cama 3', 'Cama 4'].map(n => (
              <button
                key={n}
                onClick={() => { setNombre(n); setNombreCustom(false) }}
                className={`py-3 rounded-xl border-2 font-titulo font-bold text-sm transition-all active:scale-95
                  ${nombre === n && !nombreCustom
                    ? 'border-micro-verde bg-micro-verde/10 text-micro-verde'
                    : 'border-micro-linea text-micro-suave'}`}
              >{n}</button>
            ))}
          </div>
          <button
            onClick={() => setNombreCustom(true)}
            className={`w-full py-3 rounded-xl border-2 text-sm font-semibold transition-all active:scale-95
              ${nombreCustom ? 'border-micro-verde bg-micro-verde/10 text-micro-verde' : 'border-micro-linea text-micro-suave'}`}
          >
            {nombreCustom ? '✏️ Nombre personalizado' : 'Otro nombre…'}
          </button>
          {nombreCustom && (
            <input
              type="text"
              value={nombre}
              onChange={e => setNombre(e.target.value)}
              placeholder="Ej: La de mango, Cama grande…"
              className="mt-3 w-full border-2 border-micro-verde rounded-xl px-4 py-3 text-micro-tinta font-titulo font-bold text-base focus:outline-none"
              autoFocus
            />
          )}
        </div>

        {/* FECHA */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide mb-3">Fecha</p>
          <div className="flex items-center gap-4">
            <button
              onClick={() => setFecha(ajustarFecha(fecha, -1))}
              className="w-12 h-12 rounded-full bg-micro-verde text-white text-2xl font-bold flex items-center justify-center active:scale-90 transition-transform"
            >‹</button>
            <p className="flex-1 text-center font-titulo font-bold text-micro-tinta text-2xl">
              {formatFecha(fecha)}
            </p>
            <button
              onClick={() => setFecha(ajustarFecha(fecha, 1))}
              disabled={fecha >= hoy()}
              className="w-12 h-12 rounded-full bg-micro-verde text-white text-2xl font-bold flex items-center justify-center active:scale-90 transition-transform disabled:opacity-30"
            >›</button>
          </div>
        </div>

        {/* BIOMASA */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Leaf size={18} className="text-micro-verde" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">Biomasa de lombrices</p>
          </div>
          <SelectorCantidad valor={biomasa} min={0} max={10000} paso={50} unidad="g" onChange={setBiomasa} />
        </div>

        {/* HUMEDAD */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Droplets size={18} className="text-micro-verde" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">Humedad</p>
          </div>
          <div className="grid grid-cols-3 gap-2">
            {([
              { val: 'seca',   emoji: '🌵', label: 'Seca',      sub: 'No suelta gotitas' },
              { val: 'bien',   emoji: '✅', label: 'Bien',      sub: '1-2 gotitas' },
              { val: 'mojada', emoji: '💧', label: 'Muy mojada', sub: 'Chorreo' },
            ] as const).map(({ val, emoji, label, sub }) => (
              <button
                key={val}
                onClick={() => setHumedad(val)}
                className={`flex flex-col items-center p-3 rounded-xl border-2 transition-all active:scale-95
                  ${humedad === val
                    ? 'border-micro-verde bg-micro-verde/10'
                    : 'border-micro-linea'}`}
              >
                <span className="text-2xl">{emoji}</span>
                <span className={`font-titulo font-bold text-sm mt-1 ${humedad === val ? 'text-micro-verde' : 'text-micro-tinta'}`}>{label}</span>
                <span className="text-micro-suave text-xs text-center leading-tight mt-0.5">{sub}</span>
              </button>
            ))}
          </div>
        </div>

        {/* TEMPERATURA */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Thermometer size={18} className="text-micro-verde" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">Temperatura</p>
          </div>
          <SelectorCantidad valor={temp} min={10} max={45} paso={1} unidad="°C" onChange={setTemp} />
          {temp > 30 && (
            <p className="mt-2 text-micro-tierra text-sm text-center font-semibold">
              ⚠️ Temperatura alta — da sombra a la cama
            </p>
          )}
        </div>

        {/* PH */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <FlaskConical size={18} className="text-micro-verde" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">pH</p>
          </div>
          <SelectorCantidad valor={ph} min={4} max={9} paso={1} unidad="pH" onChange={setPh} />
          {(ph < 6 || ph > 7) && (
            <p className="mt-2 text-micro-tierra text-sm text-center font-semibold">
              {ph < 6 ? '⚠️ Muy ácido — agrega carton seco' : '⚠️ Muy básico — revisa el alimento'}
            </p>
          )}
        </div>

        {/* ALIMENTO AGREGADO */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Trash2 size={18} className="text-micro-verde" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">Alimento que agregaste hoy</p>
          </div>
          <SelectorCantidad valor={alimento} min={0} max={10000} paso={100} unidad="g" onChange={setAlimento} />
        </div>

        {/* ABONO SALIENTE */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Leaf size={18} className="text-micro-tierra" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">Abono (humus) que salió</p>
          </div>
          <SelectorCantidad valor={abono} min={0} max={100} paso={1} unidad="kg" onChange={setAbono} />
        </div>

        {/* LIXIVIADO SALIENTE */}
        <div className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <div className="flex items-center gap-2 mb-3">
            <Waves size={18} className="text-micro-tierra" />
            <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide">Abono líquido (lixiviado) que salió</p>
          </div>
          <SelectorCantidad valor={lixiviado} min={0} max={50} paso={1} unidad="litros" onChange={setLixiviado} />
        </div>

        {/* GUARDAR */}
        <button
          onClick={guardar}
          className="w-full bg-micro-verde text-white font-titulo font-bold text-xl
                     py-5 rounded-2xl flex items-center justify-center gap-3
                     active:scale-95 transition-transform shadow-md"
        >
          <CheckCircle size={24} />
          Guardar registro
        </button>

        <div className="pb-4" />
      </div>
    </div>
  )
}
