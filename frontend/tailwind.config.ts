import type { Config } from 'tailwindcss'

/**
 * Paleta de marca Lombricero.
 * Extraída de Lombricero_ejemplos_Marca/ (análisis de imágenes de la carpeta).
 *
 * Colores primarios:
 *   verde-oscuro  #264020  — color principal, tierra/naturaleza
 *   verde-muy-oscuro #233619 — sombra/fondo
 *   negro         #000000
 *   coral/rojo    #D06060  — alertas críticas
 */
const config: Config = {
  content: [
    './index.html',
    './src/**/*.{js,ts,jsx,tsx}',
  ],
  theme: {
    extend: {
      colors: {
        // ── Paleta Lombricero ────────────────────────────────────────────
        'lombri': {
          // Verdes de marca
          'verde':         '#264020',   // primario — botones, headers
          'verde-oscuro':  '#233619',   // fondo oscuro, sidebar
          'verde-claro':   '#3d6b34',   // hover states
          'verde-50':      '#f0f5ee',   // fondos suaves
          'verde-100':     '#d4e5cc',

          // Semáforo de actividad
          'semaforo-verde':    '#22c55e',  // verde activo
          'semaforo-amarillo': '#eab308',  // advertencia
          'semaforo-rojo':     '#ef4444',  // crítico

          // Productos
          'humus':        '#8B6914',   // marrón tierra
          'lixiviado':    '#3B82F6',   // azul agua
          'biomasa':      '#6B21A8',   // violeta

          // UI neutros
          'fondo':        '#f9fafb',
          'superficie':   '#ffffff',
          'borde':        '#e5e7eb',
          'texto':        '#111827',
          'texto-suave':  '#6b7280',
        },
        // ── Paleta microproductor (WormPool · Lombricero) ─────────────
        'micro': {
          'verde':   '#1F5C3F',
          'verde2':  '#3D8361',
          'tierra':  '#C8643C',
          'crema':   '#F7F3EC',
          'tinta':   '#262420',
          'suave':   '#5A574E',
          'linea':   '#E4DCCD',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
        titulo: ['"Bricolage Grotesque"', 'system-ui', 'sans-serif'],
        cuerpo: ['"Instrument Sans"', 'system-ui', 'sans-serif'],
      },
      // Espaciados cómodos para touch (mínimo 44px para zonas táctiles en móvil)
      minHeight: {
        'touch': '44px',
      },
      borderRadius: {
        'xl': '1rem',
        '2xl': '1.5rem',
      },
      boxShadow: {
        'card': '0 1px 3px 0 rgba(0,0,0,0.1), 0 1px 2px 0 rgba(0,0,0,0.06)',
        'card-hover': '0 4px 6px -1px rgba(0,0,0,0.1), 0 2px 4px -1px rgba(0,0,0,0.06)',
      },
      animation: {
        'pulse-slow': 'pulse 3s cubic-bezier(0.4, 0, 0.6, 1) infinite',
        'bounce-gentle': 'bounce 1.5s infinite',
      },
    },
  },
  plugins: [],
}

export default config
