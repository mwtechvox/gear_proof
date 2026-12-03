import { Navigate, Route, Routes, useLocation } from 'react-router'
import { AuthProvider, useAuth } from './features/auth/AuthContext'
import AppShell from './layouts/AppShell'
import Dashboard from './pages/Dashboard'
import SignInPage from './pages/SignIn'
import { EquipmentPage, MetersPage, RequestsPage, SupplierPartsPage, SuppliedPage, WorkPage } from './features/workflow/Pages'
import { ClaimsPage } from './features/workflow/ClaimsPage'

function Portal() {
  const { user, loading } = useAuth()
  const location = useLocation()
  if (loading) return <div className="flex min-h-screen items-center justify-center text-sm text-muted">Ачааллаж байна...</div>
  if (!user) return location.pathname === '/sign-in' ? <SignInPage /> : <Navigate to="/sign-in" state={{ from: location.pathname }} replace />
  if (location.pathname === '/sign-in') return <Navigate to="/" replace />
  const mine = user.organization.kind === 'MINE'
  return <AppShell><Routes>
    <Route path="/" element={<Dashboard />} />
    <Route path="/equipment" element={mine ? <EquipmentPage /> : <Navigate to="/" replace />} />
    <Route path="/parts" element={!mine ? <SupplierPartsPage /> : <Navigate to="/" replace />} />
    <Route path="/requests" element={<RequestsPage />} />
    <Route path="/claims" element={<ClaimsPage />} />
    <Route path="/meters" element={mine ? <MetersPage /> : <Navigate to="/" replace />} />
    <Route path="/work" element={mine ? <WorkPage /> : <Navigate to="/" replace />} />
    <Route path="/supplied" element={!mine ? <SuppliedPage /> : <Navigate to="/" replace />} />
    <Route path="*" element={<Navigate to="/" replace />} />
  </Routes></AppShell>
}

export default function App() { return <AuthProvider><Portal /></AuthProvider> }
