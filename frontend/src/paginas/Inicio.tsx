import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { cargarComercial, type ComercialData } from '@/data/cargarContenido'
import { Icono } from '@/componentes/micro/Icono'
import { SelectorCantidad } from '@/componentes/micro/SelectorCantidad'
import { CheckCircle, ChevronRight } from 'lucide-react'
import { estimarGananciaMensual, CAMA_M2_DEFAULT, TARIFAS } from '@/data/tarifas'

export function Inicio() {
  const [data, setData] = useState<ComercialData | null>(null)
  const [camas, setCamas] = useState(1)
  const [camaM2, setCamaM2] = useState(CAMA_M2_DEFAULT)
  const nav = useNavigate()

  useEffect(() => { cargarComercial().then(setData) }, [])

  if (!data) return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-6xl animate-bounce">🪱</div>
    </div>
  )

  const estimado = estimarGananciaMensual({ camaM2, numeroCamas: camas })
  const ganancia = estimado.total
  const lombricesTotal = Math.round(TARIFAS.modelo.densidadLombricesPorM2 * camaM2 * camas)

  return (
    <div className="bg-micro-crema min-h-screen">

      {/* Header */}
      <div className="bg-micro-verde px-5 pt-10 pb-8 text-white">
        <img src="/logo.svg" alt="Lombricero" className="w-20 h-20 mb-3" />
        <h1 className="font-titulo font-bold text-3xl leading-tight">
          Lo que puedes ganar con tus lombrices
        </h1>
        <p className="mt-2 text-white/80 text-base">
          Tú cuidas la cama. Nosotros te compramos todo.
        </p>
      </div>

      <div className="px-4 py-6 space-y-5">

        {/* Tarjetas de precio */}
        <div>
          <h2 className="font-titulo font-bold text-micro-tinta text-xl mb-3">
            Te compramos a estos precios
          </h2>
          <div className="space-y-3">
            {data.precios_compra_proyecto.items.map(item => (
              <div key={item.id}
                className="bg-white rounded-2xl p-4 border border-micro-linea flex items-center gap-4 shadow-sm">
                <div className="w-14 h-14 rounded-xl bg-micro-verde/10 flex items-center justify-center shrink-0">
                  <Icono nombre={item.icono} size={30} className="text-micro-verde" />
                </div>
                <div className="flex-1">
                  <p className="font-titulo font-bold text-micro-tinta text-lg leading-tight">{item.nombre}</p>
                  <p className="text-micro-suave text-sm">{item.subtitulo}</p>
                </div>
                <div className="text-right shrink-0">
                  <p className="font-titulo font-bold text-micro-tierra text-xl">
                    ${item.precio.toFixed(2)}
                  </p>
                  <p className="text-micro-suave text-xs">/ {item.unidad}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Bloque estimado mensual */}
        <div className="bg-micro-verde rounded-2xl p-5 text-white">
          <p className="text-white/70 text-sm font-semibold uppercase tracking-wide mb-1">
            Una cama bien cuidada gana al mes
          </p>
          <p className="font-titulo font-bold text-5xl text-white">
            ${data.estimacion_mensual.total_usd}
          </p>
          <div className="flex flex-wrap gap-2 mt-3">
            {data.estimacion_mensual.desglose.map((d, i) => (
              <span key={i}
                className="bg-white/20 rounded-full px-3 py-1 text-sm">
                {d.prefijo ? `${d.prefijo} ` : ''}<strong>${d.monto}</strong> {d.etiqueta}
              </span>
            ))}
          </div>
          <p className="mt-3 text-white/70 text-xs">{data.estimacion_mensual.nota}</p>
        </div>

        {/* Calculadora */}
        <div className="bg-white rounded-2xl p-5 border border-micro-linea shadow-sm">
          <h2 className="font-titulo font-bold text-micro-tinta text-xl mb-1">
            ¿Cuánto puedes ganar tú?
          </h2>
          <p className="text-micro-suave text-sm mb-5">Ajusta el tamaño y número de camas</p>

          <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide mb-2">Tamaño de cada cama</p>
          <SelectorCantidad
            valor={camaM2} min={1} max={100} paso={1}
            unidad="m²"
            onChange={setCamaM2}
          />

          <p className="text-micro-suave text-xs font-semibold uppercase tracking-wide mt-4 mb-2">Número de camas</p>
          <SelectorCantidad
            valor={camas} min={1} max={10}
            unidad={camas === 1 ? 'cama' : 'camas'}
            onChange={setCamas}
          />

          {/* Lombrices estimadas */}
          <div className="mt-4 flex items-center justify-between bg-micro-crema rounded-xl px-4 py-3">
            <p className="text-micro-suave text-sm">Lombrices estimadas</p>
            <p className="font-titulo font-bold text-micro-tinta text-lg">
              ~{lombricesTotal.toLocaleString('es-VE')}
            </p>
          </div>

          {/* Total ganancia */}
          <div className="mt-3 bg-micro-crema rounded-xl p-4 text-center">
            <p className="text-micro-suave text-sm">
              Con {camas} {camas === 1 ? 'cama' : 'camas'} de {camaM2} m² puedes ganar
            </p>
            <p className="font-titulo font-bold text-micro-verde2 text-5xl mt-1">${ganancia}</p>
            <p className="text-micro-suave text-xs mt-1">al mes</p>
          </div>
          <div className="flex flex-wrap gap-2 mt-3 justify-center">
            <span className="bg-micro-linea rounded-full px-3 py-1 text-xs text-micro-tinta">
              <strong>${Math.round(estimado.humus + estimado.lixiviado)}</strong> abono
            </span>
            <span className="bg-micro-linea rounded-full px-3 py-1 text-xs text-micro-tinta">
              hasta <strong>${Math.round(estimado.inoculo)}</strong> lombrices
            </span>
          </div>
        </div>

        {/* Garantía */}
        <div className="flex items-start gap-3 bg-white rounded-2xl p-4 border border-micro-linea shadow-sm">
          <CheckCircle size={24} className="text-micro-verde shrink-0 mt-0.5" />
          <p className="text-micro-tinta text-sm">{data.garantia}</p>
        </div>

        {/* Cómo ganar más */}
        <div>
          <h2 className="font-titulo font-bold text-micro-tinta text-xl mb-3">Cómo ganar más</h2>
          <div className="space-y-3">
            {data.bonos.items.map((b, i) => (
              <div key={i} className="bg-white rounded-2xl p-4 border border-micro-linea flex items-start gap-3 shadow-sm">
                <div className="w-10 h-10 rounded-xl bg-micro-tierra/10 flex items-center justify-center shrink-0">
                  <Icono nombre={b.icono} size={22} className="text-micro-tierra" />
                </div>
                <div>
                  <p className="font-titulo font-bold text-micro-tinta">{b.titulo}</p>
                  <p className="text-micro-suave text-sm mt-0.5">{b.detalle}</p>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Pie */}
        <p className="text-center text-micro-suave text-sm py-2">
          No estás solo. Un técnico te visita y te ayuda.
        </p>

        {/* CTA */}
        <button
          onClick={() => nav('/avisar')}
          className="w-full bg-micro-verde text-white font-titulo font-bold text-xl
                     py-5 rounded-2xl flex items-center justify-center gap-3
                     active:scale-95 transition-transform shadow-md"
        >
          Quiero participar / vender
          <ChevronRight size={24} />
        </button>

      </div>
    </div>
  )
}
