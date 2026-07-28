import { useState } from 'react'
import { Volume2, Square } from 'lucide-react'

interface Props {
  texto: string
}

export function BotonAudio({ texto }: Props) {
  const [hablando, setHablando] = useState(false)

  const toggle = () => {
    if (hablando) {
      speechSynthesis.cancel()
      setHablando(false)
      return
    }
    const utt = new SpeechSynthesisUtterance(texto)
    utt.lang = 'es-VE'
    utt.rate = 0.9
    utt.onend = () => setHablando(false)
    utt.onerror = () => setHablando(false)
    speechSynthesis.speak(utt)
    setHablando(true)
  }

  return (
    <button
      onClick={toggle}
      aria-label={hablando ? 'Parar audio' : 'Escuchar en voz alta'}
      className="flex items-center gap-2 px-4 py-2 rounded-full border-2 border-micro-verde2
                 text-micro-verde text-sm font-cuerpo font-semibold active:scale-95 transition-transform"
    >
      {hablando ? <Square size={18} /> : <Volume2 size={18} />}
      {hablando ? 'Parar' : 'Escuchar'}
    </button>
  )
}
