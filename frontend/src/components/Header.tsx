
import { useEffect, useState } from 'react'
import { Search, Menu, Globe } from 'lucide-react'
import { useNavigate } from 'react-router-dom'

interface HeaderProps {
  onMenuClick: () => void
}

export default function Header({ onMenuClick }: HeaderProps) {

  const [symbol, setSymbol] = useState('')
  const [online, setOnline] = useState<boolean | null>(null)

  const navigate = useNavigate()

  useEffect(() => {

    let active = true

    const checkBackend = async () => {
      try {
        const response = await fetch(
          '/api/predictions/status'
        )

        if (!response.ok) {
          throw new Error('API unavailable')
        }

        const data = await response.json()

        if (active) {
          setOnline(data.status === 'online')
        }

      } catch {
        if (active) setOnline(false)
      }
    }

    void checkBackend()

    const timer = window.setInterval(
      checkBackend,
      30000
    )

    return () => {
      active = false
      window.clearInterval(timer)
    }

  }, [])

  const handleSearch = (
    event: React.FormEvent<HTMLFormElement>
  ) => {

    event.preventDefault()

    const value = symbol.trim().toUpperCase()

    if (value) {
      navigate(
        `/markets?symbol=${encodeURIComponent(value)}`
      )
    }
  }

  return (
    <header className="flex min-h-18 flex-wrap items-center justify-between gap-4 border-b border-slate-800 bg-[#0c1320] px-4 py-4 md:px-7">

      <div className="flex flex-1 items-center gap-4">

        <button
          onClick={onMenuClick}
          className="text-slate-400 lg:hidden"
          aria-label="Open menu"
        >
          <Menu size={24} />
        </button>

        <form
          onSubmit={handleSearch}
          className="flex w-full max-w-md items-center gap-3 rounded-lg border border-slate-800 bg-[#080d17] px-4 py-2.5"
        >

          <Search size={19} className="text-slate-500" />

          <input
            value={symbol}
            onChange={(event) =>
              setSymbol(event.target.value)
            }
            placeholder="Search TCS.NS, AAPL, NVDA..."
            aria-label="Search stock symbol"
            className="w-full bg-transparent text-sm outline-none placeholder:text-slate-600"
          />

        </form>

      </div>

      <div className="flex items-center gap-5">

        <div className="hidden items-center gap-2 text-xs text-slate-400 md:flex">
          <Globe size={16} />
          Global Markets
        </div>

        <div className="flex items-center gap-2 rounded-full border border-slate-800 px-3 py-2 text-xs">

          <span
            className={`h-2 w-2 rounded-full ${
              online === null
                ? 'bg-yellow-400'
                : online
                  ? 'bg-emerald-400'
                  : 'bg-red-400'
            }`}
          />

          <span className="text-slate-400">
            {online === null
              ? 'Connecting'
              : online
                ? 'API Online'
                : 'API Offline'}
          </span>

        </div>

      </div>

    </header>
  )
}
