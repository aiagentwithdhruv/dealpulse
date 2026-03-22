'use client'

import {
  AreaChart,
  Area,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Legend,
} from 'recharts'
import { formatCurrency } from '../../lib/utils'
import type { ForecastData } from '../../types'

interface ForecastChartProps {
  forecast: ForecastData
  height?: number
}

export function ForecastChart({ forecast, height = 200 }: ForecastChartProps) {
  const data = [
    {
      name: 'Current',
      expected: forecast.expected_revenue,
      best: forecast.best_case,
      worst: forecast.worst_case,
    },
    {
      name: 'Projected',
      expected: Math.round(forecast.expected_revenue * 1.05),
      best: Math.round(forecast.best_case * 1.08),
      worst: Math.round(forecast.worst_case * 0.98),
    },
  ]

  return (
    <ResponsiveContainer width="100%" height={height}>
      <AreaChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: -10 }}>
        <defs>
          <linearGradient id="gradBest" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#057642" stopOpacity={0.15} />
            <stop offset="95%" stopColor="#057642" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="gradExpected" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#0A66C2" stopOpacity={0.2} />
            <stop offset="95%" stopColor="#0A66C2" stopOpacity={0} />
          </linearGradient>
          <linearGradient id="gradWorst" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#B91C1C" stopOpacity={0.1} />
            <stop offset="95%" stopColor="#B91C1C" stopOpacity={0} />
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
        <XAxis
          dataKey="name"
          tick={{ fontSize: 11, fill: '#6B7280' }}
          tickLine={false}
          axisLine={false}
        />
        <YAxis
          tick={{ fontSize: 11, fill: '#6B7280' }}
          tickLine={false}
          axisLine={false}
          tickFormatter={(v: number) => formatCurrency(v, 'USD', 'compact')}
        />
        <Tooltip
          formatter={(value: number, name: string) => [
            formatCurrency(value),
            name.charAt(0).toUpperCase() + name.slice(1),
          ]}
          contentStyle={{
            backgroundColor: '#FFFFFF',
            border: '1px solid #E5E7EB',
            borderRadius: '6px',
            fontSize: '12px',
          }}
        />
        <Legend wrapperStyle={{ fontSize: 12, paddingTop: 8 }} />
        <Area type="monotone" dataKey="best" stroke="#057642" fill="url(#gradBest)" strokeWidth={1.5} strokeDasharray="4 2" name="Best Case" />
        <Area type="monotone" dataKey="expected" stroke="#0A66C2" fill="url(#gradExpected)" strokeWidth={2} name="Expected" />
        <Area type="monotone" dataKey="worst" stroke="#B91C1C" fill="url(#gradWorst)" strokeWidth={1.5} strokeDasharray="4 2" name="Worst Case" />
      </AreaChart>
    </ResponsiveContainer>
  )
}
