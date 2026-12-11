
import PortfolioAllocation from './PortfolioAllocation'
import PortfolioPerformance from './PortfolioPerformance'
import PortfolioConcentration from './PortfolioConcentration'

import type {
  PortfolioAnalytics
} from '../api/portfolio'


interface Props {
  analytics: PortfolioAnalytics
}


export default function PortfolioCharts({
  analytics
}: Props) {

  if (analytics.summary.valued_holdings === 0) {

    return null
  }

  return (

    <div className="space-y-6">

      <div>

        <h2 className="text-2xl font-bold text-white">
          Allocation & Performance
        </h2>

        <p className="mt-1 text-sm text-slate-400">
          Visual analysis of portfolio composition and returns
        </p>

      </div>

      <PortfolioAllocation analytics={analytics} />

      <PortfolioPerformance analytics={analytics} />

      <PortfolioConcentration analytics={analytics} />

    </div>
  )
}
