/**
 * M4 — Producción y ventas.
 * Inventario consolidado + formularios de registro (modal).
 */
import { useState } from 'react'
import { useQuery, useMutation, useQueryClient } from '@tanstack/react-query'
import { Package, X } from 'lucide-react'
import toast from 'react-hot-toast'
import { api, mensajeError } from '@/lib/api'
import { clsx } from 'clsx'

// ── Tipos ──────────────────────────────────────────────────────────────────────

interface InventarioItem {
  producto: string
  cantidad_disponible: number
  unidad_medida: string
  precio_unitario_actual?: number
}

interface Unidad { id: number; codigo: string; nombre_punto: string }

type Modal = 'humus' | 'lixiviado' | 'biomasa' | 'venta' | null

const PRODUCTO_INFO: Record<string, { emoji: string; label: string; clase: string }> = {
  humus:          { emoji: '🌱', label: 'Humus de Lombriz', clase: 'tag-humus' },
  lixiviado:      { emoji: '💧', label: 'Lixiviado',        clase: 'tag-lixiviado' },
  biomasa_fresca: { emoji: '🪱', label: 'Biomasa Fresca',   clase: 'tag-biomasa' },
  harina_lombriz: { emoji: '🌾', label: 'Harina de Lombriz',clase: 'tag-harina' },
}

const hoy = () => new Date().toISOString().split('T')[0]

// ── Componente modal genérico ─────────────────────────────────────────────────

function Modal({ titulo, onClose, children }: {
  titulo: string
  onClose: () => void
  children: React.ReactNode
}) {
  return (
    <div className="fixed inset-0 bg-black/60 flex items-end sm:items-center justify-center z-50 p-4">
      <div className="bg-white rounded-2xl w-full max-w-md max-h-[90vh] overflow-y-auto">
        <div className="flex items-center justify-between p-4 border-b border-lombri-borde">
          <h3 className="font-bold text-lombri-texto">{titulo}</h3>
          <button onClick={onClose} className="p-1 text-lombri-texto-suave hover:text-lombri-texto">
            <X size={20} />
          </button>
        </div>
        <div className="p-4 space-y-3">{children}</div>
      </div>
    </div>
  )
}

// ── Selector de unidad ────────────────────────────────────────────────────────

function SelectorUnidad({ value, onChange }: { value: string; onChange: (v: string) => void }) {
  const { data: unidades = [] } = useQuery<Unidad[]>({
    queryKey: ['unidades-lista'],
    queryFn: async () => {
      const { data } = await api.get('/unidades/')
      return data
    },
  })
  return (
    <select
      className="input-base"
      value={value}
      onChange={e => onChange(e.target.value)}
      required
    >
      <option value="">— Selecciona una unidad —</option>
      {unidades.map(u => (
        <option key={u.id} value={u.id}>{u.codigo} · {u.nombre_punto}</option>
      ))}
    </select>
  )
}

// ── Página principal ──────────────────────────────────────────────────────────

export function ProduccionPage() {
  const qc = useQueryClient()
  const [modal, setModal] = useState<Modal>(null)
  const cerrar = () => setModal(null)

  const { data: inventario = [], isLoading } = useQuery<InventarioItem[]>({
    queryKey: ['inventario'],
    queryFn: async () => {
      const { data } = await api.get('/produccion/inventario')
      return data
    },
    refetchInterval: 30_000,
  })

  const inventarioMostrado = inventario.length > 0
    ? inventario
    : Object.keys(PRODUCTO_INFO).map(p => ({
        producto: p,
        cantidad_disponible: 0,
        unidad_medida: p === 'lixiviado' ? 'litros' : 'kg',
      }))

  return (
    <div className="p-4">
      <div className="flex items-center gap-2 mb-4">
        <Package size={20} className="text-lombri-verde" />
        <h1 className="text-xl font-bold text-lombri-texto">Producción</h1>
      </div>

      {/* Inventario */}
      <h2 className="text-xs font-semibold text-lombri-texto-suave uppercase tracking-wide mb-2">
        Inventario disponible
      </h2>
      {isLoading ? (
        <div className="grid grid-cols-2 gap-3 mb-6">
          {[1,2,3,4].map(i => <div key={i} className="skeleton h-24 rounded-2xl" />)}
        </div>
      ) : (
        <div className="grid grid-cols-2 gap-3 mb-6">
          {inventarioMostrado.map(item => {
            const info = PRODUCTO_INFO[item.producto] || { emoji: '📦', label: item.producto, clase: '' }
            return (
              <div key={item.producto} className="card text-center">
                <div className="text-3xl mb-1">{info.emoji}</div>
                <p className="text-xl font-bold text-lombri-texto">
                  {item.cantidad_disponible.toFixed(1)}
                </p>
                <p className="text-xs text-lombri-texto-suave">{item.unidad_medida}</p>
                <span className={clsx(info.clase, 'mt-1 inline-block')}>{info.label}</span>
              </div>
            )
          })}
        </div>
      )}

      {/* Acciones */}
      <h2 className="text-xs font-semibold text-lombri-texto-suave uppercase tracking-wide mb-2">
        Registrar producción
      </h2>
      <div className="grid grid-cols-2 gap-3">
        {([
          { label: '🌱 Cosecha Humus', key: 'humus'     },
          { label: '💧 Lixiviado',     key: 'lixiviado' },
          { label: '🪱 Biomasa',       key: 'biomasa'   },
          { label: '🛒 Nueva Venta',   key: 'venta'     },
        ] as { label: string; key: Modal }[]).map(item => (
          <button
            key={item.key}
            className="card text-center py-4 text-lombri-verde font-semibold text-sm active:scale-95 transition-transform hover:bg-lombri-verde-50"
            onClick={() => setModal(item.key)}
          >
            {item.label}
          </button>
        ))}
      </div>

      {/* Modales */}
      {modal === 'humus'     && <ModalHumus      onClose={cerrar} onSaved={() => { cerrar(); qc.invalidateQueries({ queryKey: ['inventario'] }) }} />}
      {modal === 'lixiviado' && <ModalLixiviado  onClose={cerrar} onSaved={() => { cerrar(); qc.invalidateQueries({ queryKey: ['inventario'] }) }} />}
      {modal === 'biomasa'   && <ModalBiomasa    onClose={cerrar} onSaved={() => { cerrar(); qc.invalidateQueries({ queryKey: ['inventario'] }) }} />}
      {modal === 'venta'     && <ModalVenta      onClose={cerrar} onSaved={() => { cerrar(); qc.invalidateQueries({ queryKey: ['inventario'] }) }} inventario={inventarioMostrado} />}
    </div>
  )
}

// ── Modal Cosecha Humus ────────────────────────────────────────────────────────

function ModalHumus({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({ unidad_id: '', fecha_cosecha: hoy(), kg_producidos: '', calidad: 'estandar', observaciones: '' })

  const guardar = useMutation({
    mutationFn: () => api.post('/produccion/humus', {
      unidad_id: Number(form.unidad_id),
      fecha_cosecha: form.fecha_cosecha,
      kg_producidos: parseFloat(form.kg_producidos),
      calidad: form.calidad,
      observaciones: form.observaciones || null,
    }),
    onSuccess: () => { toast.success('Cosecha de humus registrada'); onSaved() },
    onError: e => toast.error(mensajeError(e)),
  })

  return (
    <Modal titulo="🌱 Registrar Cosecha de Humus" onClose={onClose}>
      <label className="block text-sm font-medium text-lombri-texto">Unidad</label>
      <SelectorUnidad value={form.unidad_id} onChange={v => setForm(f => ({ ...f, unidad_id: v }))} />

      <label className="block text-sm font-medium text-lombri-texto">Fecha de cosecha</label>
      <input type="date" className="input-base" value={form.fecha_cosecha}
        onChange={e => setForm(f => ({ ...f, fecha_cosecha: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Kg producidos</label>
      <input type="number" min="0.1" step="0.1" className="input-base" placeholder="ej: 5.5"
        value={form.kg_producidos} onChange={e => setForm(f => ({ ...f, kg_producidos: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Calidad</label>
      <select className="input-base" value={form.calidad} onChange={e => setForm(f => ({ ...f, calidad: e.target.value }))}>
        <option value="premium">Premium</option>
        <option value="estandar">Estándar</option>
        <option value="basico">Básico</option>
      </select>

      <label className="block text-sm font-medium text-lombri-texto">Observaciones (opcional)</label>
      <textarea className="input-base resize-none" rows={2} value={form.observaciones}
        onChange={e => setForm(f => ({ ...f, observaciones: e.target.value }))} />

      <div className="flex gap-2 pt-2">
        <button className="btn-secondary flex-1" onClick={onClose}>Cancelar</button>
        <button className="btn-primary flex-1" disabled={!form.unidad_id || !form.kg_producidos || guardar.isPending}
          onClick={() => guardar.mutate()}>
          {guardar.isPending ? 'Guardando...' : 'Registrar'}
        </button>
      </div>
    </Modal>
  )
}

// ── Modal Lixiviado ────────────────────────────────────────────────────────────

function ModalLixiviado({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({ unidad_id: '', fecha_recoleccion: hoy(), litros_producidos: '', observaciones: '' })

  const guardar = useMutation({
    mutationFn: () => api.post('/produccion/lixiviado', {
      unidad_id: Number(form.unidad_id),
      fecha_recoleccion: form.fecha_recoleccion,
      litros_producidos: parseFloat(form.litros_producidos),
      observaciones: form.observaciones || null,
    }),
    onSuccess: () => { toast.success('Lixiviado registrado'); onSaved() },
    onError: e => toast.error(mensajeError(e)),
  })

  return (
    <Modal titulo="💧 Registrar Lixiviado" onClose={onClose}>
      <label className="block text-sm font-medium text-lombri-texto">Unidad</label>
      <SelectorUnidad value={form.unidad_id} onChange={v => setForm(f => ({ ...f, unidad_id: v }))} />

      <label className="block text-sm font-medium text-lombri-texto">Fecha de recolección</label>
      <input type="date" className="input-base" value={form.fecha_recoleccion}
        onChange={e => setForm(f => ({ ...f, fecha_recoleccion: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Litros producidos</label>
      <input type="number" min="0.1" step="0.1" className="input-base" placeholder="ej: 2.0"
        value={form.litros_producidos} onChange={e => setForm(f => ({ ...f, litros_producidos: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Observaciones (opcional)</label>
      <textarea className="input-base resize-none" rows={2} value={form.observaciones}
        onChange={e => setForm(f => ({ ...f, observaciones: e.target.value }))} />

      <div className="flex gap-2 pt-2">
        <button className="btn-secondary flex-1" onClick={onClose}>Cancelar</button>
        <button className="btn-primary flex-1" disabled={!form.unidad_id || !form.litros_producidos || guardar.isPending}
          onClick={() => guardar.mutate()}>
          {guardar.isPending ? 'Guardando...' : 'Registrar'}
        </button>
      </div>
    </Modal>
  )
}

// ── Modal Biomasa ──────────────────────────────────────────────────────────────

function ModalBiomasa({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [form, setForm] = useState({ unidad_id: '', fecha_cosecha: hoy(), kg_biomasa_fresca: '', observaciones: '' })

  const guardar = useMutation({
    mutationFn: () => api.post('/produccion/biomasa', {
      unidad_id: Number(form.unidad_id),
      fecha_cosecha: form.fecha_cosecha,
      kg_biomasa_fresca: parseFloat(form.kg_biomasa_fresca),
      observaciones: form.observaciones || null,
    }),
    onSuccess: () => { toast.success('Biomasa registrada'); onSaved() },
    onError: e => toast.error(mensajeError(e)),
  })

  return (
    <Modal titulo="🪱 Registrar Biomasa" onClose={onClose}>
      <p className="text-xs text-lombri-texto-suave bg-lombri-verde-50 rounded-lg p-2">
        Registra la lombriz viva cosechada (biomasa fresca). Si luego se procesa a harina, regístralo desde el listado de biomasa.
      </p>

      <label className="block text-sm font-medium text-lombri-texto">Unidad</label>
      <SelectorUnidad value={form.unidad_id} onChange={v => setForm(f => ({ ...f, unidad_id: v }))} />

      <label className="block text-sm font-medium text-lombri-texto">Fecha de cosecha</label>
      <input type="date" className="input-base" value={form.fecha_cosecha}
        onChange={e => setForm(f => ({ ...f, fecha_cosecha: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Kg de biomasa fresca</label>
      <input type="number" min="0.1" step="0.1" className="input-base" placeholder="ej: 1.5"
        value={form.kg_biomasa_fresca} onChange={e => setForm(f => ({ ...f, kg_biomasa_fresca: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Observaciones (opcional)</label>
      <textarea className="input-base resize-none" rows={2} value={form.observaciones}
        onChange={e => setForm(f => ({ ...f, observaciones: e.target.value }))} />

      <div className="flex gap-2 pt-2">
        <button className="btn-secondary flex-1" onClick={onClose}>Cancelar</button>
        <button className="btn-primary flex-1" disabled={!form.unidad_id || !form.kg_biomasa_fresca || guardar.isPending}
          onClick={() => guardar.mutate()}>
          {guardar.isPending ? 'Guardando...' : 'Registrar'}
        </button>
      </div>
    </Modal>
  )
}

// ── Modal Nueva Venta ─────────────────────────────────────────────────────────

function ModalVenta({ onClose, onSaved, inventario }: {
  onClose: () => void
  onSaved: () => void
  inventario: InventarioItem[]
}) {
  const [form, setForm] = useState({
    comprador_nombre: '',
    comprador_telefono: '',
    fecha_venta: hoy(),
    producto: 'humus',
    cantidad: '',
    precio_unitario_bs: '',
    notas: '',
  })

  const productoMap: Record<string, string> = {
    humus: 'humus', lixiviado: 'lixiviado',
    biomasa_fresca: 'biomasa_fresca', harina_lombriz: 'harina_lombriz',
  }

  const stockDisponible = inventario.find(i => i.producto === form.producto)?.cantidad_disponible ?? 0
  const unidadMedida   = inventario.find(i => i.producto === form.producto)?.unidad_medida ?? 'kg'
  const subtotal = (parseFloat(form.cantidad) || 0) * (parseFloat(form.precio_unitario_bs) || 0)

  const guardar = useMutation({
    mutationFn: () => api.post('/ventas/', {
      comprador_nombre: form.comprador_nombre,
      comprador_telefono: form.comprador_telefono || null,
      fecha_venta: form.fecha_venta,
      notas: form.notas || null,
      lineas: [{
        producto: productoMap[form.producto],
        cantidad: parseFloat(form.cantidad),
        unidad_medida: unidadMedida,
        precio_unitario_bs: parseFloat(form.precio_unitario_bs),
      }],
    }),
    onSuccess: () => { toast.success('Venta registrada correctamente'); onSaved() },
    onError: e => toast.error(mensajeError(e)),
  })

  const valido = form.comprador_nombre && form.cantidad && form.precio_unitario_bs &&
    parseFloat(form.cantidad) > 0 && parseFloat(form.cantidad) <= stockDisponible

  return (
    <Modal titulo="🛒 Nueva Venta" onClose={onClose}>
      <label className="block text-sm font-medium text-lombri-texto">Comprador</label>
      <input className="input-base" placeholder="Nombre del comprador" value={form.comprador_nombre}
        onChange={e => setForm(f => ({ ...f, comprador_nombre: e.target.value }))} />

      <input className="input-base" placeholder="Teléfono (opcional)" type="tel" value={form.comprador_telefono}
        onChange={e => setForm(f => ({ ...f, comprador_telefono: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Fecha</label>
      <input type="date" className="input-base" value={form.fecha_venta}
        onChange={e => setForm(f => ({ ...f, fecha_venta: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Producto</label>
      <select className="input-base" value={form.producto} onChange={e => setForm(f => ({ ...f, producto: e.target.value, cantidad: '' }))}>
        {inventario.map(i => (
          <option key={i.producto} value={i.producto}>
            {PRODUCTO_INFO[i.producto]?.label ?? i.producto} — {i.cantidad_disponible.toFixed(1)} {i.unidad_medida} disponibles
          </option>
        ))}
      </select>

      <label className="block text-sm font-medium text-lombri-texto">Cantidad ({unidadMedida})</label>
      <input type="number" min="0.1" step="0.1" max={stockDisponible} className="input-base"
        placeholder={`máx ${stockDisponible.toFixed(1)}`}
        value={form.cantidad} onChange={e => setForm(f => ({ ...f, cantidad: e.target.value }))} />

      <label className="block text-sm font-medium text-lombri-texto">Precio unitario (Bs)</label>
      <input type="number" min="0" step="0.01" className="input-base" placeholder="Bs por unidad"
        value={form.precio_unitario_bs} onChange={e => setForm(f => ({ ...f, precio_unitario_bs: e.target.value }))} />

      {subtotal > 0 && (
        <div className="bg-lombri-verde-50 rounded-xl p-3 text-center">
          <p className="text-sm text-lombri-texto-suave">Total de la venta</p>
          <p className="text-2xl font-bold text-lombri-verde">Bs {subtotal.toFixed(2)}</p>
        </div>
      )}

      <div className="flex gap-2 pt-2">
        <button className="btn-secondary flex-1" onClick={onClose}>Cancelar</button>
        <button className="btn-primary flex-1" disabled={!valido || guardar.isPending}
          onClick={() => guardar.mutate()}>
          {guardar.isPending ? 'Guardando...' : 'Registrar venta'}
        </button>
      </div>
    </Modal>
  )
}
