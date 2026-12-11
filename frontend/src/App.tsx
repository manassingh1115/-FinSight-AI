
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


const queryClient = new QueryClient({

  defaultOptions: {

    queries: {

      staleTime: 60000,

      retry: 1,

      refetchOnWindowFocus: false

    }

  }

})


const modules = [

  {
    path: 'risk',
    title: 'Risk Analytics',
    description: 'Advanced financial risk metrics.'
  },

  {
    path: 'backtesting',
    title: 'Strategy Backtesting',
    description: 'Historical trading strategy evaluation.'
  },

  {
    path: 'settings',
    title: 'Settings',
    description: 'Application preferences and configuration.'
  }

]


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

            {modules.map(module => (

              <Route
                key={module.path}
                path={module.path}
                element={
                  <ModulePage
                    title={module.title}
                    description={module.description}
                  />
                }
              />

            ))}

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
