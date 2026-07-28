import {
  Sprout, Droplets, Worm, DollarSign, Star, Package,
  ShieldCheck, Apple, Utensils, ShoppingBasket, AlertTriangle, Leaf,
  ChevronRight, BookOpen,
} from 'lucide-react'

const MAP: Record<string, React.ElementType> = {
  seedling: Sprout,
  sprout: Sprout,
  drop: Droplets,
  worm: Worm,
  money: DollarSign,
  star: Star,
  box: Package,
  shield: ShieldCheck,
  apple: Apple,
  spoon: Utensils,
  basket: ShoppingBasket,
  warning: AlertTriangle,
  leaf: Leaf,
  next: ChevronRight,
  book: BookOpen,
}

interface Props {
  nombre: string
  size?: number
  className?: string
}

export function Icono({ nombre, size = 32, className = '' }: Props) {
  const Comp = MAP[nombre] ?? Leaf
  return <Comp size={size} className={className} strokeWidth={1.8} />
}
