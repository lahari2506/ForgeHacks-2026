import { lazy } from 'react'
import { Route, Routes } from 'react-router-dom'
import Layout from './components/Layout.jsx'

// Pages load on demand, which keeps the charting library out of the first bundle.
const Dashboard = lazy(() => import('./pages/Dashboard.jsx'))
const History = lazy(() => import('./pages/History.jsx'))
const InvestigationReport = lazy(() => import('./pages/InvestigationReport.jsx'))
const NewInvestigation = lazy(() => import('./pages/NewInvestigation.jsx'))
const Settings = lazy(() => import('./pages/Settings.jsx'))

export default function App() {
  return (
    <Routes>
      <Route element={<Layout />}>
        <Route path="/" element={<Dashboard />} />
        <Route path="/investigate" element={<NewInvestigation />} />
        <Route path="/reports/:id" element={<InvestigationReport />} />
        <Route path="/history" element={<History />} />
        <Route path="/settings" element={<Settings />} />
        <Route path="*" element={<p>Page not found.</p>} />
      </Route>
    </Routes>
  )
}
