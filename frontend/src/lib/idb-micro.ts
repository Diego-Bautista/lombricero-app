import { openDB, DBSchema, IDBPDatabase } from 'idb'

export interface Intencion {
  uuid: string
  accion: 'vender' | 'comprar'
  producto_id: string
  producto_nombre: string
  cantidad: number | null
  unidad: string
  seguro: boolean
  creado_en: number
  estado: 'pendiente' | 'enviado' | 'error'
  intentos: number
}

export interface RegistroCama {
  uuid: string
  nombre: string            // nombre de la cama (ej: "Cama 1", "La grande")
  fecha: string             // YYYY-MM-DD
  biomasa_g: number         // gramos de biomasa
  humedad: 'seca' | 'bien' | 'mojada'
  temperatura_c: number
  ph: number
  alimento_g: number        // gramos de alimento agregado
  abono_kg: number          // kg de humus saliente
  lixiviado_l: number       // litros de lixiviado saliente
  notas?: string
  creado_en: number
  estado: 'pendiente' | 'enviado'
}

interface MicroDB extends DBSchema {
  intenciones: {
    key: string
    value: Intencion
    indexes: { 'by-estado': string }
  }
  registros_cama: {
    key: string
    value: RegistroCama
    indexes: { 'by-fecha': string }
  }
}

let db: IDBPDatabase<MicroDB> | null = null

export async function getMicroDB() {
  if (db) return db
  db = await openDB<MicroDB>('lombricero-micro-v1', 1, {
    upgrade(d) {
      const s = d.createObjectStore('intenciones', { keyPath: 'uuid' })
      s.createIndex('by-estado', 'estado')
      const r = d.createObjectStore('registros_cama', { keyPath: 'uuid' })
      r.createIndex('by-fecha', 'fecha')
    },
  })
  return db
}

export function generarUUID(): string {
  return 'xxxxxxxx-xxxx-4xxx-yxxx-xxxxxxxxxxxx'.replace(/[xy]/g, c => {
    const r = (Math.random() * 16) | 0
    return (c === 'x' ? r : (r & 0x3) | 0x8).toString(16)
  })
}

export async function guardarIntencion(i: Omit<Intencion, 'creado_en' | 'intentos' | 'estado'>): Promise<void> {
  const d = await getMicroDB()
  await d.put('intenciones', { ...i, creado_en: Date.now(), intentos: 0, estado: 'pendiente' })
}

export async function obtenerIntenciones(): Promise<Intencion[]> {
  const d = await getMicroDB()
  return d.getAll('intenciones')
}

export async function marcarEnviada(uuid: string): Promise<void> {
  const d = await getMicroDB()
  const item = await d.get('intenciones', uuid)
  if (item) await d.put('intenciones', { ...item, estado: 'enviado' })
}

export async function obtenerPendientes(): Promise<Intencion[]> {
  const d = await getMicroDB()
  return d.getAllFromIndex('intenciones', 'by-estado', 'pendiente')
}

export async function guardarRegistroCama(r: Omit<RegistroCama, 'creado_en' | 'estado'>): Promise<void> {
  const d = await getMicroDB()
  await d.put('registros_cama', { ...r, creado_en: Date.now(), estado: 'pendiente' })
}

export async function obtenerRegistrosCama(): Promise<RegistroCama[]> {
  const d = await getMicroDB()
  const all = await d.getAll('registros_cama')
  return all.sort((a, b) => b.creado_en - a.creado_en)
}

export async function obtenerRegistrosCamaPendientes(): Promise<RegistroCama[]> {
  const d = await getMicroDB()
  return d.getAllFromIndex('registros_cama', 'by-fecha').then(all =>
    all.filter(r => r.estado === 'pendiente')
  )
}

export async function marcarRegistroCamaEnviada(uuid: string): Promise<void> {
  const d = await getMicroDB()
  const item = await d.get('registros_cama', uuid)
  if (item) await d.put('registros_cama', { ...item, estado: 'enviado' })
}
