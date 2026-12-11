
import { useEffect, useRef } from 'react'

import {
  createChart,
  CandlestickSeries,
  HistogramSeries,
  ColorType,
  CrosshairMode,
} from 'lightweight-charts'

import type { Candle } from '../api/market'

interface CandlestickChartProps {
  data: Candle[]
}

export default function CandlestickChart({
  data,
}: CandlestickChartProps) {

  const containerRef = useRef<HTMLDivElement>(null)

  useEffect(() => {

    const container = containerRef.current

    if (!container || data.length === 0) {
      return
    }

    const chart = createChart(container, {
      width: container.clientWidth,
      height: 440,

      layout: {
        background: {
          type: ColorType.Solid,
          color: '#101827',
        },
        textColor: '#94a3b8',
      },

      grid: {
        vertLines: { color: '#1e293b' },
        horzLines: { color: '#1e293b' },
      },

      crosshair: {
        mode: CrosshairMode.Normal,
      },

      rightPriceScale: {
        borderColor: '#334155',
      },

      timeScale: {
        borderColor: '#334155',
        timeVisible: false,
      },
    })

    const candleSeries = chart.addSeries(
      CandlestickSeries,
      {
        upColor: '#22c55e',
        downColor: '#ef4444',
        borderVisible: false,
        wickUpColor: '#22c55e',
        wickDownColor: '#ef4444',
      }
    )

    const volumeSeries = chart.addSeries(
      HistogramSeries,
      {
        priceFormat: {
          type: 'volume',
        },
        priceScaleId: '',
      }
    )

    candleSeries.priceScale().applyOptions({
      scaleMargins: {
        top: 0.1,
        bottom: 0.25,
      },
    })

    volumeSeries.priceScale().applyOptions({
      scaleMargins: {
        top: 0.8,
        bottom: 0,
      },
    })

    const sorted = Array.from(
      new Map(
        data.map((candle) => [candle.time, candle])
      ).values()
    ).sort(
      (a, b) => a.time.localeCompare(b.time)
    )

    candleSeries.setData(
      sorted.map((candle) => ({
        time: candle.time,
        open: candle.open,
        high: candle.high,
        low: candle.low,
        close: candle.close,
      }))
    )

    volumeSeries.setData(
      sorted
        .filter((candle) => candle.volume !== null)
        .map((candle) => ({
          time: candle.time,
          value: candle.volume ?? 0,
          color:
            candle.close >= candle.open
              ? '#22c55e55'
              : '#ef444455',
        }))
    )

    chart.timeScale().fitContent()

    const observer = new ResizeObserver(() => {
      chart.applyOptions({
        width: container.clientWidth,
      })
    })

    observer.observe(container)

    return () => {
      observer.disconnect()
      chart.remove()
    }

  }, [data])

  return (
    <div
      ref={containerRef}
      className="w-full overflow-hidden"
    />
  )
}
