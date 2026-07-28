/**
 * Store de sincronización offline (Zustand).
 *
 * Gestiona la cola de operaciones pendientes de sincronizar.
 * Se activa automáticamente cuando el navegador recupera conexión.
 */

import { create } from 'zustand'
import { api, mensajeError } from '@/lib/api'
import {
  obtenerReportesPendientes,
  marcarReporteSincronizado,
  incrementarIntentosReporte,
  obtenerCosechasPendientes,
  marcarCosechaSincronizada,
  contarPendientes,
} from '@/lib/db'

interface SyncState {
  pendientes: number
  sincronizando: boolean
  ultimaSincronizacion: Date | null
  error: string | null

  // Acciones
  actualizarConteo: () => Promise<void>
  sincronizar: () => Promise<void>
}

export const useSyncStore = create<SyncState>((set, get) => ({
  pendientes: 0,
  sincronizando: false,
  ultimaSincronizacion: null,
  error: null,

  actualizarConteo: async () => {
    const n = await contarPendientes()
    set({ pendientes: n })
  },

  sincronizar: async () => {
    if (get().sincronizando || !navigator.onLine) return

    set({ sincronizando: true, error: null })

    try {
      // ── 1. Sincronizar reportes de chat ──────────────────────────────
      const reportes = await obtenerReportesPendientes()

      if (reportes.length > 0) {
        // Enviar en batch
        const payload = reportes.map(r => ({
          uuid_cliente: r.uuid_cliente,
          unidad_id: r.unidad_id,
          fecha_reporte: r.fecha_reporte,
          kg_alimento: r.kg_alimento,
          tipo_alimento: r.tipo_alimento,
          humedad: r.humedad,
          olor: r.olor,
          incidencia_texto: r.incidencia_texto,
        }))

        try {
          const { data } = await api.post('/reportes/sync/batch', { reportes: payload })

          // Procesar resultado por UUID
          for (const [uuid, resultado] of Object.entries(data.resultados || {})) {
            const r = resultado as { estado: string }
            if (r.estado === 'creado' || r.estado === 'duplicado') {
              await marcarReporteSincronizado(uuid)
            } else {
              await incrementarIntentosReporte(uuid)
            }
          }
        } catch {
          // Fallo total del batch — incrementar intentos de todos
          for (const r of reportes) {
            await incrementarIntentosReporte(r.uuid_cliente)
          }
        }
      }

      // ── 2. Sincronizar cosechas ──────────────────────────────────────
      const cosechas = await obtenerCosechasPendientes()

      for (const cosecha of cosechas) {
        try {
          const endpoint = cosecha.tipo === 'humus'
            ? '/produccion/humus'
            : cosecha.tipo === 'lixiviado'
            ? '/produccion/lixiviado'
            : '/produccion/biomasa'

          const body = {
            uuid_cliente: cosecha.uuid_cliente,
            unidad_id: cosecha.unidad_id,
            ...(cosecha.tipo === 'humus'
              ? { fecha_cosecha: cosecha.fecha, kg_producidos: cosecha.cantidad }
              : cosecha.tipo === 'lixiviado'
              ? { fecha_recoleccion: cosecha.fecha, litros_producidos: cosecha.cantidad }
              : { fecha_cosecha: cosecha.fecha, kg_biomasa_fresca: cosecha.cantidad }),
            ...cosecha.datos_extra,
          }

          await api.post(endpoint, body)
          await marcarCosechaSincronizada(cosecha.uuid_cliente)

        } catch {
          // Continuar con las demás cosechas aunque una falle
        }
      }

      const pendientes = await contarPendientes()
      set({
        pendientes,
        sincronizando: false,
        ultimaSincronizacion: new Date(),
      })

    } catch (error) {
      set({
        sincronizando: false,
        error: mensajeError(error),
      })
    }
  },
}))
