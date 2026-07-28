/**
 * Store de autenticación (Zustand).
 *
 * Estado global del usuario autenticado.
 * Persiste en IndexedDB (no en localStorage — más seguro y funciona offline).
 */

import { create } from 'zustand'
import { api, mensajeError } from '@/lib/api'
import { guardarSesion, obtenerSesion, limpiarSesion } from '@/lib/db'

export type RolUsuario = 'admin' | 'tecnico' | 'productor' | 'comprador'

export interface UsuarioAutenticado {
  id: number
  nombre: string
  telefono: string
  rol: RolUsuario
}

interface AuthState {
  usuario: UsuarioAutenticado | null
  cargando: boolean
  inicializado: boolean

  // Acciones
  inicializar: () => Promise<void>
  login: (telefono: string, pin: string) => Promise<void>
  logout: () => Promise<void>
  cambiarPin: (pinActual: string, nuevoPin: string) => Promise<void>

  // Permisos helpers
  esAdmin: () => boolean
  esTecnico: () => boolean
  esProductor: () => boolean
  esComprador: () => boolean
  puedeGestionar: () => boolean    // admin o tecnico
}

export const useAuthStore = create<AuthState>((set, get) => ({
  usuario: null,
  cargando: false,
  inicializado: false,

  inicializar: async () => {
    /**
     * Al arrancar la app, restaurar sesión desde IndexedDB.
     * Si el token sigue vigente (no expirado), no hace falta login.
     */
    try {
      const sesion = await obtenerSesion()
      if (sesion && sesion.expira_en > Date.now()) {
        set({ usuario: sesion.usuario, inicializado: true })
      } else {
        if (sesion) await limpiarSesion()
        set({ usuario: null, inicializado: true })
      }
    } catch {
      set({ usuario: null, inicializado: true })
    }
  },

  login: async (telefono: string, pin: string) => {
    set({ cargando: true })
    try {
      const { data } = await api.post('/auth/login', { telefono, pin })

      // La API devuelve campos planos (usuario_id, nombre, rol).
      // Los mapeamos al objeto usuario que espera el store.
      const usuario: UsuarioAutenticado = {
        id:       data.usuario_id,
        nombre:   data.nombre,
        telefono: telefono,
        rol:      data.rol,
      }

      const sesion = {
        access_token:  data.access_token,
        refresh_token: data.refresh_token,
        usuario,
        expira_en: Date.now() + 30 * 24 * 60 * 60 * 1000, // 30 días
      }

      await guardarSesion(sesion)
      set({ usuario, cargando: false })

    } catch (error) {
      set({ cargando: false })
      throw new Error(mensajeError(error))
    }
  },

  logout: async () => {
    await limpiarSesion()
    set({ usuario: null })
  },

  cambiarPin: async (pinActual: string, nuevoPin: string) => {
    try {
      await api.post('/auth/cambiar-pin', {
        pin_actual: pinActual,
        pin_nuevo: nuevoPin,
      })
    } catch (error) {
      throw new Error(mensajeError(error))
    }
  },

  // Helpers de permisos
  esAdmin: () => get().usuario?.rol === 'admin',
  esTecnico: () => get().usuario?.rol === 'tecnico',
  esProductor: () => get().usuario?.rol === 'productor',
  esComprador: () => get().usuario?.rol === 'comprador',
  puedeGestionar: () => {
    const rol = get().usuario?.rol
    return rol === 'admin' || rol === 'tecnico'
  },
}))
