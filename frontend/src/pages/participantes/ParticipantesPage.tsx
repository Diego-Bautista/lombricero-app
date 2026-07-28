/**
 * M2 — Gestión de participantes (técnico/admin).
 */
import { useQuery } from '@tanstack/react-query'
import { api } from '@/lib/api'
import { Users } from 'lucide-react'

export function ParticipantesPage() {
  const { data: participantes = [], isLoading } = useQuery({
    queryKey: ['participantes'],
    queryFn: async () => {
      const { data } = await api.get('/participantes/?limit=100')
      return data
    },
  })

  return (
    <div className="p-4">
      <div className="flex items-center gap-2 mb-4">
        <Users size={20} className="text-lombri-verde" />
        <h1 className="text-xl font-bold text-lombri-texto">Participantes</h1>
        <span className="text-lombri-texto-suave text-sm ml-auto">{participantes.length}</span>
      </div>

      {isLoading ? (
        <div className="space-y-3">
          {[1, 2, 3].map(i => <div key={i} className="skeleton h-20 rounded-2xl" />)}
        </div>
      ) : (
        <div className="space-y-2">
          {(participantes as { id: number; usuario_id: number; nombre: string; telefono: string; municipio?: string; activo_proyecto: boolean; unidades: { semaforo: string }[] }[]).map(p => (
            <div key={p.id} className="card">
              <div className="flex justify-between items-start">
                <div>
                  <p className="font-semibold text-sm">{p.nombre}</p>
                  <p className="text-lombri-texto-suave text-xs">{p.telefono}</p>
                  {p.municipio && <p className="text-lombri-texto-suave text-xs">{p.municipio}</p>}
                </div>
                <div className="text-right">
                  <span className={`text-xs px-2 py-0.5 rounded-full ${
                    p.activo_proyecto ? 'semaforo-verde' : 'bg-gray-100 text-gray-600'
                  }`}>
                    {p.activo_proyecto ? 'Activo' : 'Inactivo'}
                  </span>
                  <p className="text-[10px] text-lombri-texto-suave mt-1">
                    {p.unidades.length} unidad{p.unidades.length !== 1 ? 'es' : ''}
                  </p>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}
    </div>
  )
}
