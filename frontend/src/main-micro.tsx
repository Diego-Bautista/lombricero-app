import { StrictMode } from 'react'
import { createRoot } from 'react-dom/client'
import { HashRouter, Routes, Route, Navigate } from 'react-router-dom'
import { LayoutMicro } from '@/paginas/LayoutMicro'
import { Inicio } from '@/paginas/Inicio'
import { Intencion } from '@/paginas/Intencion'
import { Aprender } from '@/paginas/Aprender'
import { MisAvisos } from '@/paginas/MisAvisos'
import { RegistrarCama } from '@/paginas/RegistrarCama'
import './index.css'

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <HashRouter>
      <Routes>
        <Route path="/" element={<LayoutMicro />}>
          <Route index element={<Navigate to="/inicio" replace />} />
          <Route path="inicio" element={<Inicio />} />
          <Route path="avisar" element={<Intencion />} />
          <Route path="aprender" element={<Aprender />} />
          <Route path="mis-avisos" element={<MisAvisos />} />
          <Route path="registrar-cama" element={<RegistrarCama />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </HashRouter>
  </StrictMode>,
)
