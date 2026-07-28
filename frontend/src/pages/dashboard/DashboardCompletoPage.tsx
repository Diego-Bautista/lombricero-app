/**
 * M5 — Dashboard completo (requiere autenticación).
 * Triple impacto: social, ambiental, económico.
 */
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { Leaf, Package, TrendingUp, Users, Trophy } from 'lucide-react'

export function DashboardCompletoPage() {
  const { data, isLoading } = useQuery({
    queryKey: ['dashboard-completo'],
    queryFn: async () => {
      const { data } = await api.get('/dashboard/completo')
      return data
    },
    staleTime: 5 * 60 * 1000,
  })

  return (
    <div className="p-4">
      <h1 className="text-xl font-bold text-lombri-texto mb-4">Dashboard de Impacto</h1>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3, 4].map(i => <div key={i} className="skeleton h-20 rounded-2xl" />)}
        </div>
      ) : data ? (
        <div className="space-y-4">
          {/* Impacto ambiental */}
          <section>
            <h2 className="text-sm font-semibold text-lombri-texto-suave uppercase mb-2">
              🌍 Impacto Ambiental
            </h2>
            <div className="grid grid-cols-2 gap-3">
              <div className="card text-center">
                <Leaf size={24} className="mx-auto text-green-500 mb-1" />
                <p className="text-xl font-bold">{(data.co2_evitado_kg || 0).toFixed(0)}</p>
                <p className="text-xs text-lombri-texto-suave">kg CO₂ evitado</p>
              </div>
              <div className="card text-center">
                <Package size={24} className="mx-auto text-amber-500 mb-1" />
                <p className="text-xl font-bold">{(data.total_residuos_kg || 0).toFixed(0)}</p>
                <p className="text-xs text-lombri-texto-suave">kg residuos desviados</p>
              </div>
            </div>
          </section>

          {/* Producción */}
          <section>
            <h2 className="text-sm font-semibold text-lombri-texto-suave uppercase mb-2">
              📦 Producción
            </h2>
            <div className="grid grid-cols-2 gap-3">
              <div className="card text-center">
                <p className="text-2xl font-bold text-amber-600">{(data.total_humus_kg || 0).toFixed(1)}</p>
                <p className="text-xs text-lombri-texto-suave">kg humus</p>
              </div>
              <div className="card text-center">
                <p className="text-2xl font-bold text-blue-600">{(data.total_lixiviado_litros || 0).toFixed(1)}</p>
                <p className="text-xs text-lombri-texto-suave">L lixiviado</p>
              </div>
            </div>
          </section>

          {/* Social */}
          <section>
            <h2 className="text-sm font-semibold text-lombri-texto-suave uppercase mb-2">
              👥 Impacto Social
            </h2>
            <div className="card flex items-center gap-4">
              <Users size={32} className="text-lombri-verde" />
              <div>
                <p className="text-2xl font-bold">{data.total_participantes || 0}</p>
                <p className="text-lombri-texto-suave text-sm">familias participantes activas</p>
              </div>
            </div>
          </section>

          {/* Ranking */}
          {data.ranking_mes && data.ranking_mes.length > 0 && (
            <section>
              <h2 className="text-sm font-semibold text-lombri-texto-suave uppercase mb-2 flex items-center gap-1">
                <Trophy size={14} /> Ranking del mes
              </h2>
              <div className="space-y-2">
                {data.ranking_mes.slice(0, 5).map((r: { posicion: number; nombre: string; puntos_total: number; dias_con_reporte: number }, i: number) => (
                  <div key={i} className="card flex items-center gap-3">
                    <span className="text-2xl font-bold text-lombri-verde w-8 text-center">
                      {r.posicion === 1 ? '🥇' : r.posicion === 2 ? '🥈' : r.posicion === 3 ? '🥉' : `#${r.posicion}`}
                    </span>
                    <div className="flex-1">
                      <p className="font-semibold text-sm">{r.nombre}</p>
                      <p className="text-xs text-lombri-texto-suave">{r.dias_con_reporte} días activos</p>
                    </div>
                    <span className="text-lombri-verde font-bold text-sm">
                      {r.puntos_total.toFixed(0)} pts
                    </span>
                  </div>
                ))}
              </div>
            </section>
          )}
        </div>
      ) : (
        <div className="card text-center py-8 text-lombri-texto-suave">
          <TrendingUp size={40} className="mx-auto mb-2" />
          <p>Calculando métricas...</p>
        </div>
      )}
    </div>
  )
}
