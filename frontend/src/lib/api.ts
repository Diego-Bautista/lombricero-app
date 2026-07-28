/**
 * Cliente HTTP para Lombricero API.
 *
 * - Interceptor de autenticación: añade Bearer token automáticamente
 * - Interceptor de refresh: renueva el token cuando expira (401)
 * - Compresión de imágenes: antes de cualquier POST con foto
 * - Timeout ajustado a conexiones venezolanas lentas: 15s
 */

import axios, { AxiosError } from 'axios'
import { guardarSesion, obtenerSesion, limpiarSesion } from './db'

const BASE_URL = import.meta.env.VITE_API_URL || ''

export const api = axios.create({
  baseURL: `${BASE_URL}/api/v1`,
  timeout: 15_000,  // 15s — Venezuela: conexiones lentas
  headers: {
    'Content-Type': 'application/json',
  },
})

// ── Interceptor de REQUEST: añadir token ─────────────────────────────────────
api.interceptors.request.use(async config => {
  const sesion = await obtenerSesion()
  if (sesion?.access_token) {
    config.headers.Authorization = `Bearer ${sesion.access_token}`
  }
  return config
})

// ── Interceptor de RESPONSE: refresh automático ───────────────────────────────
let isRefreshing = false
let failedQueue: Array<{
  resolve: (value: string) => void
  reject: (reason: unknown) => void
}> = []

function processQueue(error: unknown, token: string | null) {
  failedQueue.forEach(p => {
    if (error) {
      p.reject(error)
    } else {
      p.resolve(token!)
    }
  })
  failedQueue = []
}

api.interceptors.response.use(
  res => res,
  async (error: AxiosError) => {
    const original = error.config as typeof error.config & { _retry?: boolean }

    if (error.response?.status === 401 && !original?._retry) {
      if (isRefreshing) {
        // Esperar al refresh en curso
        return new Promise((resolve, reject) => {
          failedQueue.push({ resolve, reject })
        }).then(token => {
          original!.headers!.Authorization = `Bearer ${token}`
          return api(original!)
        })
      }

      original!._retry = true
      isRefreshing = true

      const sesion = await obtenerSesion()
      if (!sesion?.refresh_token) {
        await limpiarSesion()
        window.location.href = '/login'
        return Promise.reject(error)
      }

      try {
        const { data } = await axios.post(`${BASE_URL}/api/v1/auth/refresh`, {
          refresh_token: sesion.refresh_token,
        })

        const nuevaSesion = {
          ...sesion,
          access_token: data.access_token,
          refresh_token: data.refresh_token || sesion.refresh_token,
          expira_en: Date.now() + 30 * 24 * 60 * 60 * 1000,
        }
        await guardarSesion(nuevaSesion)

        processQueue(null, data.access_token)
        original!.headers!.Authorization = `Bearer ${data.access_token}`
        return api(original!)

      } catch (refreshError) {
        processQueue(refreshError, null)
        await limpiarSesion()
        window.location.href = '/login'
        return Promise.reject(refreshError)
      } finally {
        isRefreshing = false
      }
    }

    return Promise.reject(error)
  }
)

// ── Compresión de imagen ──────────────────────────────────────────────────────
/**
 * Comprime una imagen a ≤500 KB (máximo permitido por la API).
 * Usa Canvas API — funciona offline, no requiere conexión.
 *
 * REGLA: toda foto DEBE pasar por esta función antes de enviarse.
 * La API rechaza imágenes > 500 KB.
 */
export async function comprimirImagen(
  file: File,
  maxKB = 500,
  maxWidth = 1280
): Promise<File> {
  return new Promise((resolve, reject) => {
    const img = new Image()
    const url = URL.createObjectURL(file)
    img.onload = () => {
      URL.revokeObjectURL(url)

      const canvas = document.createElement('canvas')
      let { width, height } = img

      // Reducir dimensiones si es necesario
      if (width > maxWidth) {
        height = Math.round((height * maxWidth) / width)
        width = maxWidth
      }

      canvas.width = width
      canvas.height = height

      const ctx = canvas.getContext('2d')!
      ctx.drawImage(img, 0, 0, width, height)

      // Comprimir iterativamente hasta llegar a ≤maxKB
      const comprimir = (calidad: number): void => {
        canvas.toBlob(
          blob => {
            if (!blob) return reject(new Error('No se pudo comprimir la imagen'))

            const kb = blob.size / 1024
            if (kb <= maxKB || calidad <= 0.3) {
              resolve(new File([blob], file.name, { type: 'image/jpeg' }))
            } else {
              comprimir(calidad - 0.1)
            }
          },
          'image/jpeg',
          calidad
        )
      }

      comprimir(0.85)
    }
    img.onerror = () => reject(new Error('No se pudo cargar la imagen'))
    img.src = url
  })
}

// ── Tipos de respuesta ────────────────────────────────────────────────────────

export interface TokenResponse {
  access_token: string
  refresh_token: string
  token_type: string
  usuario: {
    id: number
    nombre: string
    telefono: string
    rol: 'admin' | 'tecnico' | 'productor' | 'comprador'
  }
}

export interface ApiError {
  detail: string | { msg: string; type: string }[]
}

/** Extrae mensaje legible de errores de la API */
export function mensajeError(error: unknown): string {
  if (axios.isAxiosError(error)) {
    const data = error.response?.data as ApiError | undefined
    if (!data) {
      if (error.code === 'ECONNABORTED') return 'Tiempo de espera agotado. Verifica tu conexión.'
      if (!navigator.onLine) return 'Sin conexión a internet. El reporte se guardará localmente.'
      return 'Error de conexión. Intenta de nuevo.'
    }
    if (typeof data.detail === 'string') return data.detail
    if (Array.isArray(data.detail)) return data.detail.map(e => e.msg).join(', ')
  }
  if (error instanceof Error) return error.message
  return 'Error desconocido'
}
