import { Component, type ReactNode } from 'react'

interface Props { children: ReactNode }
interface State { error: Error | null }

export class ErrorBoundaryMicro extends Component<Props, State> {
  state: State = { error: null }

  static getDerivedStateFromError(error: Error): State {
    return { error }
  }

  render() {
    if (this.state.error) {
      return (
        <div className="min-h-screen bg-micro-crema flex flex-col items-center justify-center p-8 text-center">
          <div className="text-6xl mb-4">⚠️</div>
          <h1 className="font-titulo font-bold text-micro-tinta text-2xl mb-2">
            Algo salió mal
          </h1>
          <p className="text-micro-suave text-sm mb-6">
            {this.state.error.message}
          </p>
          <button
            onClick={() => { this.setState({ error: null }); window.location.hash = '#/micro/inicio' }}
            className="bg-micro-verde text-white font-titulo font-bold px-6 py-4 rounded-2xl"
          >
            Volver al inicio
          </button>
        </div>
      )
    }
    return this.props.children
  }
}
