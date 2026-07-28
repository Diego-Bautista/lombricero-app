import { useEffect, useState } from 'react'
import { cargarEducacion, type Leccion, type EducacionData } from '@/data/cargarContenido'
import { Icono } from '@/componentes/micro/Icono'
import { BotonAudio } from '@/componentes/micro/BotonAudio'
import { ChevronLeft, ChevronRight, AlertTriangle, CheckCircle2 } from 'lucide-react'

export function Aprender() {
  const [data, setData] = useState<EducacionData | null>(null)
  const [leccionActiva, setLeccionActiva] = useState<Leccion | null>(null)

  useEffect(() => { cargarEducacion().then(setData) }, [])

  if (!data) return (
    <div className="flex items-center justify-center min-h-screen">
      <div className="text-6xl animate-bounce">🪱</div>
    </div>
  )

  if (leccionActiva) {
    const idx = data.lecciones.findIndex(l => l.id === leccionActiva.id)
    const siguiente = data.lecciones[idx + 1] ?? null

    const textoAudio = [
      `Lección: ${leccionActiva.titulo}.`,
      `Qué vas a lograr: ${leccionActiva.objetivo}.`,
      ...leccionActiva.pasos.map(p => p.texto),
      leccionActiva.senal_ok ? `Señal de que va bien: ${leccionActiva.senal_ok}` : '',
      leccionActiva.cuidado ? `Cuidado: ${leccionActiva.cuidado}` : '',
    ].filter(Boolean).join(' ')

    return (
      <div className="min-h-screen bg-micro-crema">
        <div className="bg-micro-verde px-5 pt-10 pb-6 text-white">
          <button
            onClick={() => setLeccionActiva(null)}
            className="flex items-center gap-1 text-white/70 text-sm mb-4"
          >
            <ChevronLeft size={18} /> Lecciones
          </button>
          <div className="flex items-start gap-4">
            <div className="w-14 h-14 rounded-xl bg-white/20 flex items-center justify-center shrink-0">
              <Icono nombre={leccionActiva.icono} size={28} className="text-white" />
            </div>
            <h1 className="font-titulo font-bold text-2xl leading-tight">{leccionActiva.titulo}</h1>
          </div>
        </div>

        <div className="px-4 py-6 space-y-5">

          {/* Objetivo */}
          <div className="bg-micro-verde/10 rounded-2xl p-4 border border-micro-verde/20">
            <p className="text-xs font-semibold text-micro-verde uppercase tracking-wide mb-1">
              Qué vas a lograr
            </p>
            <p className="text-micro-tinta font-semibold">{leccionActiva.objetivo}</p>
          </div>

          {/* Audio */}
          <div className="flex justify-end">
            <BotonAudio texto={textoAudio} />
          </div>

          {/* Pasos */}
          <div className="space-y-3">
            {leccionActiva.pasos.map((paso, i) => (
              <div
                key={i}
                className={`bg-white rounded-2xl p-4 border shadow-sm flex items-start gap-3
                  ${paso.tipo === 'si' ? 'border-micro-verde/40' :
                    paso.tipo === 'no' ? 'border-micro-tierra/40' : 'border-micro-linea'}`}
              >
                <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0 text-sm font-bold
                  ${paso.tipo === 'si' ? 'bg-micro-verde text-white' :
                    paso.tipo === 'no' ? 'bg-micro-tierra text-white' : 'bg-micro-crema text-micro-tinta border border-micro-linea'}`}
                >
                  {paso.tipo === 'si' ? '✓' : paso.tipo === 'no' ? '✗' : i + 1}
                </div>
                <p className="text-micro-tinta text-base leading-snug">{paso.texto}</p>
              </div>
            ))}
          </div>

          {/* Cuidado */}
          {leccionActiva.cuidado && (
            <div className="bg-micro-tierra/10 rounded-2xl p-4 border border-micro-tierra/30 flex items-start gap-3">
              <AlertTriangle size={22} className="text-micro-tierra shrink-0 mt-0.5" />
              <div>
                <p className="font-titulo font-bold text-micro-tierra text-sm">Cuidado</p>
                <p className="text-micro-tinta text-sm mt-0.5">{leccionActiva.cuidado}</p>
              </div>
            </div>
          )}

          {/* Señal OK */}
          {leccionActiva.senal_ok && (
            <div className="bg-micro-verde/10 rounded-2xl p-4 border border-micro-verde/30 flex items-start gap-3">
              <CheckCircle2 size={22} className="text-micro-verde shrink-0 mt-0.5" />
              <div>
                <p className="font-titulo font-bold text-micro-verde text-sm">Señal de que va bien</p>
                <p className="text-micro-tinta text-sm mt-0.5">{leccionActiva.senal_ok}</p>
              </div>
            </div>
          )}

          {/* Siguiente lección */}
          {siguiente && (
            <button
              onClick={() => setLeccionActiva(siguiente)}
              className="w-full bg-micro-verde text-white font-titulo font-bold text-lg
                         py-5 rounded-2xl flex items-center justify-center gap-3
                         active:scale-95 transition-transform shadow-md"
            >
              Siguiente: {siguiente.titulo}
              <ChevronRight size={22} />
            </button>
          )}

        </div>
      </div>
    )
  }

  // Lista de lecciones
  return (
    <div className="min-h-screen bg-micro-crema">
      <div className="bg-micro-verde px-5 pt-10 pb-6 text-white">
        <div className="text-4xl mb-3">📚</div>
        <h1 className="font-titulo font-bold text-3xl">Aprender</h1>
        <p className="text-white/70 mt-1">Buenas prácticas de lombricultura</p>
      </div>

      <div className="px-4 py-6 space-y-3">
        {data.lecciones.map((l, i) => (
          <button
            key={l.id}
            onClick={() => setLeccionActiva(l)}
            className="w-full bg-white rounded-2xl p-4 border border-micro-linea shadow-sm
                       flex items-center gap-4 active:scale-95 transition-transform text-left"
          >
            <div className="w-14 h-14 rounded-xl bg-micro-verde/10 flex items-center justify-center shrink-0">
              <Icono nombre={l.icono} size={28} className="text-micro-verde" />
            </div>
            <div className="flex-1">
              <p className="text-xs text-micro-suave mb-0.5">Lección {i + 1}</p>
              <p className="font-titulo font-bold text-micro-tinta text-lg leading-tight">{l.titulo}</p>
            </div>
            <ChevronRight size={20} className="text-micro-suave shrink-0" />
          </button>
        ))}
      </div>
    </div>
  )
}
