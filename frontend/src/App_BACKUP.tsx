import { BrowserRouter, Routes, Route } from 'react-router-dom'
import Dashboard from './pages/Dashboard'
import PatientJourney from './pages/PatientJourney'
import Alerts from './pages/Alerts'

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/"            element={<Dashboard />} />
        <Route path="/patient/:id" element={<PatientJourney />} />
        <Route path="/alerts"      element={<Alerts />} />
      </Routes>
    </BrowserRouter>
  )
}
