
import {
  flattenMetrics,
  formatValue,
  getValueColor,
} from '../utils/analysis'

interface SignalTableProps {
  data: unknown
  title?: string
}

export default function SignalTable({
  data,
  title = 'Signal Analysis',
}: SignalTableProps) {

  const metrics = flattenMetrics(data)

  return (
    <section className="rounded-xl border border-slate-800 bg-[#101827] p-5">

      <h2 className="mb-5 text-lg font-semibold">
        {title}
      </h2>

      {metrics.length === 0 ? (

        <p className="text-sm text-slate-500">
          No analysis records available.
        </p>

      ) : (

        <div className="overflow-x-auto">

          <table className="w-full text-left text-sm">

            <thead className="border-b border-slate-800 text-xs text-slate-500">

              <tr>
                <th className="px-3 py-3">Indicator</th>
                <th className="px-3 py-3">Result</th>
              </tr>

            </thead>

            <tbody>

              {metrics.map((metric) => (

                <tr
                  key={metric.key}
                  className="border-b border-slate-800/60"
                >

                  <td className="px-3 py-3 text-slate-400">

                    {metric.label}

                    <p className="mt-1 text-[10px] text-slate-600">
                      {metric.key}
                    </p>

                  </td>

                  <td className={`max-w-lg break-words px-3 py-3 ${getValueColor(metric.value)}`}>

                    {formatValue(metric.value)}

                  </td>

                </tr>

              ))}

            </tbody>

          </table>

        </div>

      )}

    </section>
  )
}
