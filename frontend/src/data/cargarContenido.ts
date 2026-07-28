// Importados directamente — funcionan sin red, sin fetch, dentro del APK
import comercialRaw from './comercial.json'
import educacionRaw from './educacion.json'

export interface ItemPrecio {
  id: string
  nombre: string
  subtitulo: string
  icono: string
  precio: number
  unidad: string
}

export interface DesgloseMensual {
  etiqueta: string
  monto: number
  prefijo?: string
}

export interface BonusItem {
  icono: string
  titulo: string
  detalle: string
}

export interface ProductoIntencion {
  id: string
  nombre: string
  icono: string
  unidad: string
  dir: ('vender' | 'comprar')[]
}

export interface ComercialData {
  moneda: string
  precios_compra_proyecto: { items: ItemPrecio[] }
  estimacion_mensual: {
    total_usd: number
    desglose: DesgloseMensual[]
    nota: string
  }
  garantia: string
  bonos: { items: BonusItem[] }
  productos_intencion: { items: ProductoIntencion[] }
}

export interface Paso {
  tipo?: 'si' | 'no'
  texto: string
}

export interface Leccion {
  id: string
  icono: string
  titulo: string
  objetivo: string
  pasos: Paso[]
  senal_ok?: string
  cuidado?: string
}

export interface EducacionData {
  version: string
  lecciones: Leccion[]
}

export async function cargarComercial(): Promise<ComercialData> {
  return comercialRaw as unknown as ComercialData
}

export async function cargarEducacion(): Promise<EducacionData> {
  return educacionRaw as unknown as EducacionData
}
