import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { cargarComercial, type ProductoIntencion, type ComercialData } from '@/data/cargarContenido'
import { Icono } from '@/componentes/micro/Icono'
import { SelectorCantidad } from '@/componentes/micro/SelectorCantidad'
import { guardarIntencion, generarUUID } from '@/lib/idb-micro'
import { CheckCircle, MessageCircle, ChevronLeft, ClipboardList, HandCoins } from 'lucide-react'

type Paso = 'menu' | 'accion' | 'producto' | 'cantidad' | 'confirmar' | 'listo'

const WHATSAPP_COORDINADOR = 'https://wa.me/584226690370'

export function Intencion() {
  const [data, setData] = useState<ComercialData | null>(null)
  const [paso, setPaso] = useState<Paso>('menu')
  const [accion, setAccion] = useState<'vender' | 'comprar' | null>(null)
  const [producto, setProducto] = useState<ProductoIntencion | null>(null)
  const [cantidad, setCantidad] = useState(10)
  const [sinCerteza, setSinCerteza] = useState(false)
  const nav = useNavigate()
  useEffect(() => { cargarComercial().then(setData) }, [])

  if (!data) return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-6xl animate-bounce">🪱</div>
    </div>
  )

  const productosFiltrados = accion
    ? data.productos_intencion.items.filter(p => p.dir.includes(accion))
    : []

  const confirmar = async () => {
    if (!accion || !producto) return
    await guardarIntencion({
      uuid: generarUUID(),
      accion,
      producto_id: producto.id,
      producto_nombre: producto.nombre,
      cantidad: sinCerteza ? null : cantidad,
      unidad: producto.unidad,
      seguro: !sinCerteza,
    })
    setPaso('listo')

    // Intentar sincronizar si hay red y hay backend configurado
    const backendUrl = import.meta.env.VITE_BACKEND_URL ?? ''
    if (navigator.onLine && backendUrl) {
      try {
        const { obtenerPendientes, marcarEnviada } = await import('@/lib/idb-micro')
        const pendientes = await obtenerPendientes()
        await Promise.allSettled(pendientes.map(async i => {
          const r = await fetch(`${backendUrl}/api/micro/intenciones/`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(i),
          })
          if (r.ok) await marcarEnviada(i.uuid)
        }))
      } catch {
        // Silencioso — la UI ya mostró "guardado"
      }
    }
  }

  const volver = () => {
    if (paso === 'accion') setPaso('menu')
    else if (paso === 'producto') { setPaso('accion'); setAccion(null) }
    else if (paso === 'cantidad') { setPaso('producto'); setProducto(null) }
    else if (paso === 'confirmar') setPaso('cantidad')
    else nav('/inicio')
  }

  return (
    <div className="min-h-screen bg-micro-crema">
      {/* Header */}
      <div className="bg-micro-verde px-5 pt-10 pb-6 text-white">
        <button onClick={volver} className="flex items-center gap-1 text-white/70 text-sm mb-4 py-2 pr-4">
          <ChevronLeft size={18} /> Atrás
        </button>
        <h1 className="font-titulo font-bold text-2xl leading-tight">
          {paso === 'menu' && '¿Qué quieres hacer?'}
          {paso === 'accion' && 'Vender o comprar'}
          {paso === 'producto' && `¿Qué quieres ${accion}?`}
          {paso === 'cantidad' && '¿Cuánto?'}
          {paso === 'confirmar' && 'Revisar y avisar'}
          {paso === 'listo' && '¡Aviso guardado!'}
        </h1>
      </div>

      <div className="px-4 py-6 space-y-4">

        {/* MENÚ PRINCIPAL */}
        {paso === 'menu' && (
          <div className="space-y-3">
            <button
              onClick={() => setPaso('accion')}
              className="w-full bg-white rounded-2xl p-5 border-2 border-micro-linea
                         flex items-center gap-4 active:scale-95 transition-transform shadow-sm"
            >
              <div className="w-14 h-14 rounded-xl bg-micro-verde/10 flex items-center justify-center shrink-0">
                <HandCoins size={30} className="text-micro-verde" />
              </div>
              <div className="text-left">
                <p className="font-titulo font-bold text-micro-tinta text-xl">Vender o Comprar</p>
                <p className="text-micro-suave text-sm">Avisa lo que quieres entregar o recibir</p>
              </div>
            </button>

            <button
              onClick={() => nav('/registrar-cama')}
              className="w-full bg-white rounded-2xl p-5 border-2 border-micro-linea
                         flex items-center gap-4 active:scale-95 transition-transform shadow-sm"
            >
              <div className="w-14 h-14 rounded-xl bg-micro-tierra/10 flex items-center justify-center shrink-0">
                <ClipboardList size={30} className="text-micro-tierra" />
              </div>
              <div className="text-left">
                <p className="font-titulo font-bold text-micro-tinta text-xl">Datos de mi cama</p>
                <p className="text-micro-suave text-sm">Temperatura, pH, humedad, abono y más</p>
              </div>
            </button>

            <button
              onClick={() => nav('/mis-avisos')}
              className="w-full text-center text-micro-verde text-sm font-semibold py-3"
            >
              Ver mis avisos anteriores →
            </button>
          </div>
        )}

        {/* PASO 1: ACCIÓN */}
        {paso === 'accion' && (
          <div className="space-y-3">
            <p className="text-micro-suave text-sm">¿Qué quieres hacer?</p>
            {(['vender', 'comprar'] as const).map(a => (
              <button
                key={a}
                onClick={() => { setAccion(a); setPaso('producto') }}
                className="w-full bg-white rounded-2xl p-5 border-2 border-micro-linea
                           flex items-center gap-4 active:scale-95 transition-transform shadow-sm"
              >
                <div className="text-4xl">{a === 'vender' ? '📤' : '📥'}</div>
                <div className="text-left">
                  <p className="font-titulo font-bold text-micro-tinta text-xl capitalize">{a}</p>
                  <p className="text-micro-suave text-sm">
                    {a === 'vender' ? 'Lo que produzco' : 'Lo que necesito'}
                  </p>
                </div>
              </button>
            ))}
          </div>
        )}

        {/* PASO 2: PRODUCTO */}
        {paso === 'producto' && (
          <div className="space-y-3">
            {productosFiltrados.map(p => (
              <button
                key={p.id}
                onClick={() => { setProducto(p); setCantidad(10); setSinCerteza(false); setPaso('cantidad') }}
                className="w-full bg-white rounded-2xl p-5 border-2 border-micro-linea
                           flex items-center gap-4 active:scale-95 transition-transform shadow-sm"
              >
                <div className="w-14 h-14 rounded-xl bg-micro-verde/10 flex items-center justify-center shrink-0">
                  <Icono nombre={p.icono} size={30} className="text-micro-verde" />
                </div>
                <p className="font-titulo font-bold text-micro-tinta text-lg text-left">{p.nombre}</p>
              </button>
            ))}
          </div>
        )}

        {/* PASO 3: CANTIDAD */}
        {paso === 'cantidad' && producto && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl p-5 border border-micro-linea shadow-sm">
              <SelectorCantidad
                valor={cantidad}
                min={1}
                max={500}
                paso={producto.unidad === 'kg' ? 5 : 1}
                unidad={producto.unidad}
                onChange={v => { setCantidad(v); setSinCerteza(false) }}
              />
            </div>
            <button
              onClick={() => { setSinCerteza(true); setPaso('confirmar') }}
              className="w-full py-4 rounded-2xl border-2 border-micro-linea text-micro-suave
                         font-semibold text-center active:scale-95 transition-transform"
            >
              No estoy seguro / lo que salga
            </button>
            <button
              onClick={() => setPaso('confirmar')}
              className="w-full bg-micro-verde text-white font-titulo font-bold text-xl
                         py-5 rounded-2xl active:scale-95 transition-transform shadow-md"
            >
              Continuar
            </button>
          </div>
        )}

        {/* PASO 4: CONFIRMAR */}
        {paso === 'confirmar' && producto && accion && (
          <div className="space-y-5">
            <div className="bg-white rounded-2xl p-5 border border-micro-linea shadow-sm text-center">
              <div className="w-20 h-20 rounded-full bg-micro-verde/10 flex items-center justify-center mx-auto mb-4">
                <Icono nombre={producto.icono} size={40} className="text-micro-verde" />
              </div>
              <p className="text-micro-suave text-base">Quieres</p>
              <p className="font-titulo font-bold text-micro-tinta text-2xl mt-1">
                {accion === 'vender' ? 'VENDER' : 'COMPRAR'}
              </p>
              <p className="font-titulo font-bold text-micro-tierra text-2xl">
                {sinCerteza ? 'Lo que salga' : `${cantidad} ${producto.unidad}`}
              </p>
              <p className="font-titulo font-bold text-micro-tinta text-xl mt-1">
                de {producto.nombre}
              </p>
            </div>

            <button
              onClick={confirmar}
              className="w-full bg-micro-verde text-white font-titulo font-bold text-xl
                         py-5 rounded-2xl active:scale-95 transition-transform shadow-md"
            >
              Avisar ✓
            </button>
          </div>
        )}

        {/* PASO 5: LISTO */}
        {paso === 'listo' && (
          <div className="space-y-5 text-center">
            <div className="bg-white rounded-2xl p-8 border border-micro-linea shadow-sm">
              <CheckCircle size={64} className="text-micro-verde mx-auto mb-4" />
              <p className="font-titulo font-bold text-micro-tinta text-2xl">
                {navigator.onLine ? '✔ Aviso enviado' : '✔ Guardado'}
              </p>
              {!navigator.onLine && (
                <p className="text-micro-suave text-sm mt-2">
                  Sin señal ahora. Se enviará automáticamente cuando vuelva la conexión.
                </p>
              )}
            </div>

            <div className="bg-white rounded-2xl p-5 border border-micro-linea shadow-sm">
              <p className="text-micro-suave text-sm mb-3">
                Si quieres, también puedes avisar por WhatsApp:
              </p>
              <a
                href={WHATSAPP_COORDINADOR}
                target="_blank"
                rel="noopener noreferrer"
                className="flex items-center justify-center gap-3 bg-green-500 text-white
                           font-titulo font-bold text-lg py-4 rounded-xl active:scale-95 transition-transform"
              >
                <MessageCircle size={22} />
                Escribir al coordinador
              </a>
            </div>

            <button
              onClick={() => { setPaso('accion'); setAccion(null); setProducto(null) }}
              className="w-full py-4 rounded-2xl border-2 border-micro-verde text-micro-verde
                         font-titulo font-bold text-lg active:scale-95 transition-transform"
            >
              Hacer otro aviso
            </button>
          </div>
        )}

      </div>
    </div>
  )
}
