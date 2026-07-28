// ============================================================================
// tarifas.ts — Precios al microproductor y estimador de ganancias
// Lombricero PWA · WormPool / El Guayabo
// ----------------------------------------------------------------------------
// FUENTE ÚNICA DE VERDAD de los precios. Si cambia lo que le pagamos al
// microproductor (o Andrés negocia mejor con Bananera), se edita SOLO acá.
// Ninguna pantalla debe tener precios "a mano": todas importan de este archivo.
// ============================================================================

// ┌────────────────────────────────────────────────────────────────────────┐
// │  PARÁMETROS — ÚNICO PUNTO DE EDICIÓN                                  │
// └────────────────────────────────────────────────────────────────────────┘
export const TARIFAS = {
  vigenteDesde: '2026-07',

  // Precio que le PAGAMOS al microproductor por lo que entrega, con calidad OK
  precioMicroproductor: {
    humus:     0.05,   // $ por kilo   (abono sólido)
    lixiviado: 0.10,   // $ por litro  (abono líquido) — antes 0.25, bajó con el precio de Bananera
    inoculo:   2.00,   // $ por kilo   (lombrices + sustrato)
  },

  // Umbral de calidad para pagar el inóculo
  minLombricesPorKgInoculo: 100,

  // Modelo de producción (para PROYECTAR ganancias antes de tener registros reales)
  // Basado en los datos del proyecto, densidad conservadora.
  modelo: {
    humusKgPorM2Mes:        19.3,
    lixiviadoLPorM2Mes:     6,
    densidadLombricesPorM2: 3000,
    lombricesPorKgInoculo:  100,
    // ⚠️ NOTA: el volante y la app usan MÍN. 100 lombrices/kg,
    // pero el modelo de acopio a Bananera se calculó con 200/kg.
    // Son estándares distintos — si se unifica, editar solo esta línea.
    porcentajeInoculoCosechadoMes: 0.10,
  },
} as const

// Tamaño estándar de referencia (cama tipo del proyecto: ~4 m × 5 m)
export const CAMA_M2_DEFAULT = 20

// ============================================================================
// TIPOS
// ============================================================================
export interface ProduccionEntregada {
  humusKg?: number
  lixiviadoL?: number
  inoculoKg?: number
}

export interface DesglosePago {
  humus: number
  lixiviado: number
  inoculo: number
  total: number
}

// ============================================================================
// 1) PAGO REAL — lo que se le paga por lo que YA entregó
// ============================================================================
export function calcularPago(p: ProduccionEntregada): DesglosePago {
  const t = TARIFAS.precioMicroproductor
  const humus     = redondear((p.humusKg     ?? 0) * t.humus)
  const lixiviado = redondear((p.lixiviadoL  ?? 0) * t.lixiviado)
  const inoculo   = redondear((p.inoculoKg   ?? 0) * t.inoculo)
  return { humus, lixiviado, inoculo, total: redondear(humus + lixiviado + inoculo) }
}

// ============================================================================
// 2) ESTIMADOR — lo que PODRÍA ganar según el tamaño de su cama
//    Proyección en régimen (mes 4–6+), no el primer mes.
// ============================================================================
export function estimarGananciaMensual(opciones: {
  camaM2: number
  numeroCamas?: number
  porcentajeInoculoCosechado?: number
}): DesglosePago & { porCama: DesglosePago } {
  const m = TARIFAS.modelo
  const camas = opciones.numeroCamas ?? 1
  const pctInoc = opciones.porcentajeInoculoCosechado ?? m.porcentajeInoculoCosechadoMes

  const humusKg    = m.humusKgPorM2Mes * opciones.camaM2
  const lixiviadoL = m.lixiviadoLPorM2Mes * opciones.camaM2
  const poblacion  = m.densidadLombricesPorM2 * opciones.camaM2
  const inoculoKg  = (poblacion / m.lombricesPorKgInoculo) * pctInoc

  const porCama = calcularPago({ humusKg, lixiviadoL, inoculoKg })

  return {
    porCama,
    humus:     redondear(porCama.humus * camas),
    lixiviado: redondear(porCama.lixiviado * camas),
    inoculo:   redondear(porCama.inoculo * camas),
    total:     redondear(porCama.total * camas),
  }
}

// ============================================================================
// Utilidades de formato
// ============================================================================
export function redondear(n: number): number {
  return Math.round(n * 100) / 100
}

export function formatoDinero(n: number): string {
  return '$' + redondear(n).toLocaleString('es-VE', {
    minimumFractionDigits: 2,
    maximumFractionDigits: 2,
  })
}
