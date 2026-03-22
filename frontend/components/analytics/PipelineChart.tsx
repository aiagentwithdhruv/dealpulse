'use client'

import {
  BarChart,
  Bar,
  XAxis,
  YAxis,
  CartesianGrid,
  Tooltip,
  ResponsiveContainer,
  Cell,
} from 'recharts'
import { formatCurrency } from '../../lib/utils'
import { DEAL_STAGE_LABELS, DEAL_STAGE_ORDER } from '../../lib/constants'
import type { PipelineData } from '../../types'

interface PipelineChartProps {
  pipeline: PipelineData
  height?: number
}

const stageBarColors: Record<string, string> = {
  prospecting: '#9CA3AF',
  qualification: '#60A5FA',
  discovery: '#3B82F6',
  demo: '#0A66C2',
  proposal: '#B45309',
  negotiation: '#F97316',
  closed_won: '#057642',
  closed_lost: '#B91C1C',
}

export function PipelineChart({ pipeline, height = 280 }: PipelineChartProps) {
  const data = DEAL_STAGE_ORDER.filter((stage) => stage !== 'closed_won' && stage !== 'closed_lost')
    .map((stage) => ({
      stage,
      label: DEAL_STAGE_LABELS[stage],
      count: pipeline.deals_by_stage[stage] ?? 0,
      color: stageBarColors[stage],
    }))
    .filter((d) => d.count > 0)

  return (
    <ResponsiveContainer width="100%" height={height}>
      <BarChart data={data} margin={{ top: 4, right: 4, bottom: 0, left: -20 }}>
        <CartesianGrid strokeDasharray="3 3" stroke="#E5E7EB" vertical={false} />
        <XAxis
          dataKey="label"
          tick={{ fontSize: 11, fill: '#6B7280' }}
          tickLine={false}
          axisLine={false}
        />
        <YAxis
          tick={{ fontSize: 11, fill: '#6B7280' }}
          tickLine={false}
          axisLine={false}
          allowDecimals={false}
        />
        <Tooltip
          contentStyle={{
            backgroundColor: '#FFFFFF',
            border: '1px solid #E5E7EB',
            borderRadius: '6px',
            fontSize: '12px',
          }}
          formatter={(value: number) => [value, 'Deals']}
          labelStyle={{ color: '#111827', fontWeight: 600 }}
        />
        <Bar dataKey="count" radius={[4, 4, 0, 0]}>
          {data.map((entry) => (
            <Cell key={entry.stage} fill={entry.color} />
          ))}
        </Bar>
      </BarChart>
    </ResponsiveContainer>
  )
}
