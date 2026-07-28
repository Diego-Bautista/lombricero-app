interface Props {
  valor: number
  min?: number
  max?: number
  paso?: number
  unidad?: string
  onChange: (v: number) => void
}

export function SelectorCantidad({ valor, min = 0, max = 999, paso = 1, unidad, onChange }: Props) {
  const dec = () => onChange(Math.max(min, valor - paso))
  const inc = () => onChange(Math.min(max, valor + paso))

  return (
    <div className="flex items-center gap-4">
      <button
        onClick={dec}
        disabled={valor <= min}
        aria-label="Menos"
        className="w-14 h-14 rounded-full bg-micro-verde text-white text-3xl font-bold
                   flex items-center justify-center active:scale-90 transition-transform
                   disabled:opacity-30 select-none"
      >
        −
      </button>
      <div className="flex-1 text-center">
        <span className="text-4xl font-titulo font-bold text-micro-tinta">{valor}</span>
        {unidad && <span className="ml-2 text-micro-suave text-lg">{unidad}</span>}
      </div>
      <button
        onClick={inc}
        disabled={valor >= max}
        aria-label="Más"
        className="w-14 h-14 rounded-full bg-micro-verde text-white text-3xl font-bold
                   flex items-center justify-center active:scale-90 transition-transform
                   disabled:opacity-30 select-none"
      >
        +
      </button>
    </div>
  )
}
