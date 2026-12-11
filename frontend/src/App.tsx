
import {
  BrowserRouter,
  Routes,
  Route,
  Navigate
} from 'react-router-dom'

import {
  QueryClient,
  QueryClientProvider
} from '@tanstack/react-query'

import AuthProvider from './auth/AuthContext'
import ProtectedRoute from './auth/ProtectedRoute'

import DashboardLayout from './layouts/DashboardLayout'

import Overview from './pages/Overview'
import MarketExplorer from './pages/MarketExplorer'
import TechnicalAnalysis from './pages/TechnicalAnalysis'
import Predictions from './pages/Predictions'
import Explainability from './pages/Explainability'
import Watchlist from './pages/Watchlist'
import Portfolio from './pages/Portfolio'
import RiskAnalytics from './pages/RiskAnalytics'
import Backtesting from './pages/Backtesting'

import Login from './pages/Login'
import Register from './pages/Register'
import Settings from './pages/Settings'

const queryClient = new QueryClient({

  defaultOptions: {

    queries: {

      staleTime: 60000,

      retry: 1,

      refetchOnWindowFocus: false

    }

  }

})

export default function App() {

  return (

    <QueryClientProvider client={queryClient}>

      <BrowserRouter>

        <AuthProvider>

          <Routes>

            <Route
              path="/login"
              element={<Login />}
            />

            <Route
              path="/register"
              element={<Register />}
            />

            <Route element={<ProtectedRoute />}>

              <Route element={<DashboardLayout />}>

                <Route
                  index
                  element={<Overview />}
                />

                <Route
                  path="markets"
                  element={<MarketExplorer />}
                />

                <Route
                  path="technical"
                  element={<TechnicalAnalysis />}
                />

                <Route
                  path="predictions"
                  element={<Predictions />}
                />

                <Route
                  path="explainability"
                  element={<Explainability />}
                />

                <Route
                  path="watchlist"
                  element={<Watchlist />}
                />

                <Route
                  path="portfolio"
                  element={<Portfolio />}
                />

                <Route
                  path="risk"
                  element={<RiskAnalytics />}
                />

                <Route
                  path="backtesting"
                  element={<Backtesting />}
                />

                <Route
                  path="settings"
                  element={<Settings />}
                />

              </Route>

            </Route>

            <Route
              path="*"
              element={<Navigate to="/" replace />}
            />

          </Routes>

        </AuthProvider>

      </BrowserRouter>

    </QueryClientProvider>

  )
}
