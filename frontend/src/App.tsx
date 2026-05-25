import { Routes, Route } from 'react-router-dom'
import { AppLayout } from './components/layout/AppLayout'
import { DashboardPage } from './pages/DashboardPage'
import { MigrationCreatePage } from './pages/MigrationCreatePage'
import ProfilingReviewPage from './pages/ProfilingReviewPage'

function App() {
  return (
    <Routes>
      {/* Dashboard lives inside the main layout with sidebar */}
      <Route element={<AppLayout />}>
        <Route path="/" element={<DashboardPage />} />
      </Route>

      {/* Wizard takes over the full page with its own step sidebar */}
      <Route path="/migrations/new" element={<MigrationCreatePage />} />
      <Route path="/migrations/resume/:id" element={<MigrationCreatePage isResuming={true} />} />
      <Route path="/migrations/:id/profile-review" element={<ProfilingReviewPage />} />
    </Routes>
  )
}

export default App
