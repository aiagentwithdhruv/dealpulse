'use client'

import {
  LineChart,
  Line,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  ReferenceLine,
} from 'recharts'
import { formatDate } from '../../lib/utils'
import { SCORE_THRESHOLDS } from '../../lib/constants'
import type { DealScoreHistory } from '../../types'

interface ScoreChartProps {
  history: DealScoreHistory[]
  height?: number
}

export function ScoreChart({ history, height = 200 }: ScoreChartProps) {
  const data = history.map((h) => ({
    date: formatDate(h.recorded_at, 'MMM d'),
    score: h.score,
    fullDate: h.recorded_at,
  }))

  return (
    <ResponsiveContainer width="100%" height={height}>
      <LineChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: -24 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
        <XAxis
          dataKey="date"
          tick={{ fontSize: 11, fill: '#6B7280' }}
          tickLine={false}
          axisLine={false}
        />
        <YAxis
          domain={[0, 100]}
          tick={{ fontSize: 11, fill: '#6B7280' }}
          tickLine={false}
          axisLine={false}
          tickCount={5}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: '#FFFFFF',
            border: '1px solid #E5E7EB',
            borderRadius: '6px',
            fontSize: '12px',
          }}
          labelStyle={{ color: '#111827', fontWeight: 600 }}
          formatter={(value: number) => [value, 'Score']}
        />
        <ReferenceLine
          y={SCORE_THRESHOLDS.HIGH}
          stroke="#057642"
          strokeDasharray="4 2"
          strokeWidth={1}
        />
        <ReferenceLine
          y={SCORE_THRESHOLDS.MEDIUM}
          stroke="#B45309"
          strokeDasharray="4 2"
          strokeWidth={1}
        />
        <Line
          type="monotone"
          dataKey="score"
          stroke="#0A66C2"
          strokeWidth={2}
          dot={{ r: 3, fill: '#0A66C2', strokeWidth: 0 }}
          activeDot={{ r: 5, fill: '#0A66C2' }}
        />
      </LineChart>
    </ResponsiveContainer>
  )
}
