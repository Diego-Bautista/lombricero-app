import { useEffect, useState } from 'react'
import { useNavigate } from 'react-router-dom'
import { obtenerIntenciones, type Intencion } from '@/lib/idb-micro'
import { CheckCircle2, Clock, ChevronLeft } from 'lucide-react'

export function MisAvisos() {
  const [avisos, setAvisos] = useState<Intencion[]>([])
  const nav = useNavigate()

  useEffect(() => {
    obtenerIntenciones().then(all => setAvisos([...all].sort((a, b) => b.creado_en - a.creado_en)))
  }, [])

  return (
    <div className="min-h-screen bg-micro-crema">
      <div className="bg-micro-verde px-5 pt-10 pb-6 text-white">
        <button onClick={() => nav('/avisar')} className="flex items-center gap-1 text-white/70 text-sm mb-4">
          <ChevronLeft size={18} /> Volver
        </button>
        <h1 className="font-titulo font-bold text-2xl">Mis avisos</h1>
      </div>

      <div className="px-4 py-6 space-y-3">
        {avisos.length === 0 ? (
          <div className="text-center py-16 text-micro-suave">
            <p className="text-4xl mb-3">📋</p>
            <p>Todavía no has hecho ningún aviso.</p>
          </div>
        ) : avisos.map(a => (
          <div key={a.uuid}
            className="bg-white rounded-2xl p-4 border border-micro-linea shadow-sm flex items-center gap-3">
            <div className={`w-8 h-8 rounded-full flex items-center justify-center shrink-0
              ${a.estado === 'enviado' ? 'bg-micro-verde/10' : 'bg-amber-100'}`}>
              {a.estado === 'enviado'
                ? <CheckCircle2 size={20} className="text-micro-verde" />
                : <Clock size={20} className="text-amber-600" />}
            </div>
            <div className="flex-1">
              <p className="font-titulo font-bold text-micro-tinta">
                {a.accion === 'vender' ? 'Vender' : 'Comprar'} {a.producto_nombre}
              </p>
              <p className="text-micro-suave text-sm">
                {a.seguro ? `${a.cantidad} ${a.unidad}` : 'Cantidad: lo que salga'} ·{' '}
                {new Date(a.creado_en).toLocaleDateString('es-VE')}
              </p>
            </div>
            <span className={`text-xs font-semibold px-2 py-1 rounded-full
              ${a.estado === 'enviado' ? 'bg-micro-verde/10 text-micro-verde' : 'bg-amber-100 text-amber-700'}`}>
              {a.estado === 'enviado' ? '✔ enviado' : '⏳ pendiente'}
            </span>
          </div>
        ))}
      </div>
    </div>
  )
}
