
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

import DashboardLayout from './layouts/DashboardLayout'

import Overview from './pages/Overview'
import ModulePage from './pages/ModulePage'
import Predictions from './pages/Predictions'
import MarketExplorer from './pages/MarketExplorer'
import TechnicalAnalysis from './pages/TechnicalAnalysis'
import Explainability from './pages/Explainability'
import Watchlist from './pages/Watchlist'
import Portfolio from './pages/Portfolio'
import RiskAnalytics from './pages/RiskAnalytics'
import Backtesting from './pages/Backtesting'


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

        <Routes>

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
              element={
                <ModulePage
                  title="Settings"
                  description="Application preferences and configuration."
                />
              }
            />

            <Route
              path="*"
              element={<Navigate to="/" replace />}
            />

          </Route>

        </Routes>

      </BrowserRouter>

    </QueryClientProvider>

  )

}
