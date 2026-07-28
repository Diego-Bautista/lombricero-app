/**
 * M5 — Dashboard público de triple impacto.
 * Sin autenticación. Visible en /dashboard.
 * Muestra CO₂ evitado, kg producidos, ventas del mes.
 */
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { Leaf, Package, TrendingUp } from 'lucide-react'

interface DashboardPublicoData {
  total_residuos_kg: number
  co2_evitado_kg: number
  total_humus_kg: number
  total_lixiviado_litros: number
  total_participantes: number
  cita_co2: string
  ultimo_calculo?: string
}

export function DashboardPublico() {
  const { data, isLoading } = useQuery<DashboardPublicoData>({
    queryKey: ['dashboard-publico'],
    queryFn: async () => {
      const { data } = await api.get('/dashboard/publico')
      return data
    },
    staleTime: 10 * 60 * 1000,
  })

  return (
    <div className="min-h-screen bg-lombri-verde-oscuro text-white p-6">
      {/* Header */}
      <div className="text-center mb-8">
        <div className="text-6xl mb-3">🪱</div>
        <h1 className="text-3xl font-bold">Lombricero</h1>
        <p className="text-white/60 text-sm mt-1">
          Parroquia El Guayabo, Yaracuy · Venezuela
        </p>
        <p className="text-white/50 text-xs mt-1">Impacto acumulado del proyecto</p>
      </div>

      {isLoading ? (
        <div className="space-y-4">
          {[1, 2, 3].map(i => (
            <div key={i} className="bg-white/10 rounded-2xl h-24 animate-pulse" />
          ))}
        </div>
      ) : data ? (
        <div className="space-y-4 max-w-sm mx-auto">
          {/* CO₂ evitado */}
          <div className="bg-white/10 backdrop-blur rounded-2xl p-5 border border-white/20">
            <div className="flex items-center gap-3 mb-2">
              <Leaf size={28} className="text-green-400" />
              <div>
                <p className="text-3xl font-bold text-green-400">
                  {data.co2_evitado_kg.toLocaleString('es-VE', { maximumFractionDigits: 0 })} kg
                </p>
                <p className="text-white/70 text-sm">CO₂ equivalente evitado</p>
              </div>
            </div>
            <p className="text-white/50 text-xs italic">{data.cita_co2}</p>
          </div>

          {/* Humus producido */}
          <div className="bg-white/10 backdrop-blur rounded-2xl p-5 border border-white/20">
            <div className="flex items-center gap-3">
              <Package size={28} className="text-amber-400" />
              <div>
                <p className="text-3xl font-bold text-amber-400">
                  {data.total_humus_kg.toLocaleString('es-VE')} kg
                </p>
                <p className="text-white/70 text-sm">Humus de lombriz producido</p>
              </div>
            </div>
          </div>

          {/* Participantes */}
          <div className="bg-white/10 backdrop-blur rounded-2xl p-5 border border-white/20">
            <div className="flex items-center gap-3">
              <TrendingUp size={28} className="text-blue-400" />
              <div>
                <p className="text-3xl font-bold text-blue-400">
                  {data.total_participantes}
                </p>
                <p className="text-white/70 text-sm">Familias participantes activas</p>
              </div>
            </div>
          </div>

          {data.ultimo_calculo && (
            <p className="text-center text-white/40 text-xs">
              Actualizado: {new Date(data.ultimo_calculo).toLocaleDateString('es-VE')}
            </p>
          )}
        </div>
      ) : (
        <div className="text-center text-white/50 mt-12">
          <p>No hay datos disponibles aún.</p>
        </div>
      )}

      <div className="mt-8 text-center">
        <a href="/login" className="text-white/60 text-sm underline">
          Acceder a mi cuenta →
        </a>
      </div>
    </div>
  )
}
