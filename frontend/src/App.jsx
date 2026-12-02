import { Navigate, Route, Routes } from 'react-router-dom'
import { ToastProvider } from './components/Toast'
import AppLayout from './layouts/AppLayout'
import Landing from './pages/Landing'
import Dashboard from './pages/Dashboard'
import DatasetExplorer from './pages/DatasetExplorer'
import PredictionLab from './pages/PredictionLab'
import ExplainableAI from './pages/ExplainableAI'
import ModelComparison from './pages/ModelComparison'
import BiologicalInsights from './pages/BiologicalInsights'
import Workflow from './pages/Workflow'
import Reports from './pages/Reports'
import About from './pages/About'

export default function App() {
  return (
    <ToastProvider>
      <Routes>
        <Route path="/" element={<Landing />} />
        <Route path="/app" element={<AppLayout />}>
          <Route index element={<Navigate to="dashboard" replace />} />
          <Route path="dashboard" element={<Dashboard />} />
          <Route path="datasets" element={<DatasetExplorer />} />
          <Route path="lab" element={<PredictionLab />} />
          <Route path="explain" element={<ExplainableAI />} />
          <Route path="models" element={<ModelComparison />} />
          <Route path="biology" element={<BiologicalInsights />} />
          <Route path="workflow" element={<Workflow />} />
          <Route path="reports" element={<Reports />} />
          <Route path="about" element={<About />} />
        </Route>
        <Route path="*" element={<Navigate to="/" replace />} />
      </Routes>
    </ToastProvider>
  )
}
