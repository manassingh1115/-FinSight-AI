
interface ScoreGaugeProps {
  title: string
  score: number
}

export default function ScoreGauge({
  title,
  score,
}: ScoreGaugeProps) {

  const value = Math.min(100, Math.max(0, score))

  const color =
    value >= 70
      ? '#34d399'
      : value >= 40
        ? '#fbbf24'
        : '#f87171'

  const circumference = Math.PI * 70

  return (
    <div className="rounded-xl border border-slate-800 bg-[#101827] p-5">

      <h3 className="text-center text-sm text-slate-400">
        {title}
      </h3>

      <svg
        viewBox="0 0 180 110"
        className="mx-auto mt-4 w-full max-w-52"
        role="img"
        aria-label={`${title}: ${value.toFixed(2)} out of 100`}
      >

        <path
          d="M 20 90 A 70 70 0 0 1 160 90"
          fill="none"
          stroke="#263244"
          strokeWidth="12"
          strokeLinecap="round"
        />

        <path
          d="M 20 90 A 70 70 0 0 1 160 90"
          fill="none"
          stroke={color}
          strokeWidth="12"
          strokeLinecap="round"
          strokeDasharray={`${circumference}`}
          strokeDashoffset={
            circumference * (1 - value / 100)
          }
        />

        <text
          x="90"
          y="75"
          textAnchor="middle"
          fontSize="27"
          fontWeight="bold"
          fill={color}
        >
          {value.toFixed(1)}
        </text>

        <text
          x="90"
          y="95"
          textAnchor="middle"
          fontSize="11"
          fill="#94a3b8"
        >
          OUT OF 100
        </text>

      </svg>

    </div>
  )
}
