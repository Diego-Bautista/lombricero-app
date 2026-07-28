/**
 * Capa de persistencia offline con IndexedDB (via idb).
 *
 * Stores:
 *   - reportes_pendientes: reportes creados offline, en cola para sync
 *   - cosechas_pendientes: cosechas (humus/lixiviado/biomasa) pendientes de sync
 *   - unidades_cache: cache de unidades para UI offline
 *   - auth_cache: token y usuario autenticado
 *
 * Estrategia de sync:
 *   Al recuperar conexión, el SW o el hook useSyncQueue envía cada
 *   registro pendiente con su uuid_cliente para deduplicación.
 */

import { openDB, DBSchema, IDBPDatabase } from 'idb'

// ── Tipos ───────────────────────────────────────────────────────────────────

export interface ReportePendiente {
  uuid_cliente: string        // UUID v4 generado localmente
  unidad_id: number
  fecha_reporte: string       // ISO string
  kg_alimento?: number | null
  tipo_alimento?: string | null
  humedad?: 'seca' | 'optima' | 'saturada' | null
  olor?: 'sin_olor' | 'tierra' | 'acido' | 'putrefaccion' | null
  incidencia_texto?: string | null
  foto_base64?: string | null  // foto comprimida, pendiente de upload
  foto_nombre?: string | null
  creado_en: number           // Date.now()
  intentos: number
  ultimo_error?: string
}

export interface CosechaPendiente {
  uuid_cliente: string
  tipo: 'humus' | 'lixiviado' | 'biomasa'
  unidad_id: number
  fecha: string
  cantidad: number            // kg o litros
  datos_extra?: Record<string, unknown>
  creado_en: number
  intentos: number
}

export interface UnidadCache {
  id: number
  codigo: string
  nombre_punto: string
  tipo_punto: string
  municipio?: string
  semaforo: 'verde' | 'amarillo' | 'rojo'
  dias_sin_reporte: number
  fecha_ultimo_reporte?: string
  responsable_nombre?: string
  actualizado_en: number      // Date.now()
}

export interface AuthCache {
  key: 'session'
  access_token: string
  refresh_token: string
  usuario: {
    id: number
    nombre: string
    telefono: string
    rol: 'admin' | 'tecnico' | 'productor' | 'comprador'
  }
  expira_en: number           // timestamp ms
}

// ── Schema de la DB ─────────────────────────────────────────────────────────

interface LombriceroDB extends DBSchema {
  reportes_pendientes: {
    key: string                 // uuid_cliente
    value: ReportePendiente
    indexes: { 'by-unidad': number; 'by-fecha': number }
  }
  cosechas_pendientes: {
    key: string
    value: CosechaPendiente
    indexes: { 'by-tipo': string }
  }
  unidades_cache: {
    key: number                 // id
    value: UnidadCache
    indexes: { 'by-semaforo': string }
  }
  auth_cache: {
    key: string                 // 'session'
    value: AuthCache
  }
}

// ── Singleton de la DB ──────────────────────────────────────────────────────

let dbInstance: IDBPDatabase<LombriceroDB> | null = null

export async function getDB(): Promise<IDBPDatabase<LombriceroDB>> {
  if (dbInstance) return dbInstance

  dbInstance = await openDB<LombriceroDB>('lombricero-v1', 1, {
    upgrade(db) {
      // Reportes pendientes de sync
      const reportes = db.createObjectStore('reportes_pendientes', {
        keyPath: 'uuid_cliente',
      })
      reportes.createIndex('by-unidad', 'unidad_id')
      reportes.createIndex('by-fecha', 'creado_en')

      // Cosechas pendientes
      const cosechas = db.createObjectStore('cosechas_pendientes', {
        keyPath: 'uuid_cliente',
      })
      cosechas.createIndex('by-tipo', 'tipo')

      // Cache de unidades para UI offline
      const unidades = db.createObjectStore('unidades_cache', {
        keyPath: 'id',
      })
      unidades.createIndex('by-semaforo', 'semaforo')

      // Auth cache
      db.createObjectStore('auth_cache', { keyPath: 'key' })
    },
  })

  return dbInstance
}

// ── Helpers de reportes ──────────────────────────────────────────────────────

export async function guardarReportePendiente(
  reporte: Omit<ReportePendiente, 'creado_en' | 'intentos'>
): Promise<void> {
  const db = await getDB()
  await db.put('reportes_pendientes', {
    ...reporte,
    creado_en: Date.now(),
    intentos: 0,
  })
}

export async function obtenerReportesPendientes(): Promise<ReportePendiente[]> {
  const db = await getDB()
  return db.getAll('reportes_pendientes')
}

export async function marcarReporteSincronizado(uuid: string): Promise<void> {
  const db = await getDB()
  await db.delete('reportes_pendientes', uuid)
}

export async function contarPendientes(): Promise<number> {
  const db = await getDB()
  const [rep, cos] = await Promise.all([
    db.count('reportes_pendientes'),
    db.count('cosechas_pendientes'),
  ])
  return rep + cos
}

export async function incrementarIntentosReporte(uuid: string): Promise<void> {
  const db = await getDB()
  const reporte = await db.get('reportes_pendientes', uuid)
  if (reporte) {
    await db.put('reportes_pendientes', {
      ...reporte,
      intentos: reporte.intentos + 1,
    })
  }
}

// ── Helpers de cosechas ──────────────────────────────────────────────────────

export async function guardarCosechaPendiente(
  cosecha: Omit<CosechaPendiente, 'creado_en' | 'intentos'>
): Promise<void> {
  const db = await getDB()
  await db.put('cosechas_pendientes', {
    ...cosecha,
    creado_en: Date.now(),
    intentos: 0,
  })
}

export async function obtenerCosechasPendientes(): Promise<CosechaPendiente[]> {
  const db = await getDB()
  return db.getAll('cosechas_pendientes')
}

export async function marcarCosechaSincronizada(uuid: string): Promise<void> {
  const db = await getDB()
  await db.delete('cosechas_pendientes', uuid)
}

// ── Helpers de unidades (cache) ───────────────────────────────────────────────

export async function cacheUnidades(unidades: UnidadCache[]): Promise<void> {
  const db = await getDB()
  const tx = db.transaction('unidades_cache', 'readwrite')
  await Promise.all([
    ...unidades.map(u => tx.store.put({ ...u, actualizado_en: Date.now() })),
    tx.done,
  ])
}

export async function obtenerUnidadesCache(): Promise<UnidadCache[]> {
  const db = await getDB()
  return db.getAll('unidades_cache')
}

// ── Helpers de auth ──────────────────────────────────────────────────────────

export async function guardarSesion(session: Omit<AuthCache, 'key'>): Promise<void> {
  const db = await getDB()
  await db.put('auth_cache', { key: 'session', ...session })
}

export async function obtenerSesion(): Promise<AuthCache | undefined> {
  const db = await getDB()
  return db.get('auth_cache', 'session')
}

export async function limpiarSesion(): Promise<void> {
  const db = await getDB()
  await db.delete('auth_cache', 'session')
}

// ── UUID v4 simple (sin dependencia) ────────────────────────────────────────

export function generarUUID(): string {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
    const r = (Math.random() * 16) | 0
    return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16)
  })
}
