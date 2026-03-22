'use client'

import { useEffect, useState } from 'react'
import { ClipboardList, Search } from 'lucide-react'
import { callsService } from '../../../services/calls'
import { DataTable, type Column } from '../../../components/ui/DataTable'
import { CallStatusBadge } from '../../../components/ui/Badge'
import { Input } from '../../../components/ui/Input'
import { Button } from '../../../components/ui/Button'
import { Avatar } from '../../../components/ui/Avatar'
import { formatDate, formatDuration, getScoreColor } from '../../../lib/utils'
import { ROUTES } from '../../../lib/constants'
import { useRouter } from 'next/navigation'
import type { Call } from '../../../types'

export default function ReviewsPage() {
  const router = useRouter()
  const [calls, setCalls] = useState<Call[]>([])
  const [total, setTotal] = useState(0)
  const [isLoading, setIsLoading] = useState(true)
  const [search, setSearch] = useState('')

  useEffect(() => {
    setIsLoading(true)
    callsService
      .list({ status: 'ended', limit: 20, search: search || undefined })
      .then((res) => {
        setCalls(res.data)
        setTotal(res.total)
      })
      .finally(() => setIsLoading(false))
  }, [search])

  const columns: Column<Call>[] = [
    {
      key: 'deal',
      header: 'Deal',
      render: (row) => (
        <div>
          <p className="font-semibold text-text-primary">{row.deal_name ?? '—'}</p>
          <p className="text-xs text-text-muted">{row.contact_name ?? '—'}</p>
        </div>
      ),
    },
    {
      key: 'rep',
      header: 'Rep',
      render: (row) =>
        row.rep_name ? (
          <div className="flex items-center gap-2">
            <Avatar name={row.rep_name} size="xs" />
            <span>{row.rep_name}</span>
          </div>
        ) : (
          <span className="text-text-muted">—</span>
        ),
    },
    {
      key: 'score',
      header: 'Score',
      align: 'center',
      render: (row) =>
        row.deal_score !== undefined ? (
          <span className="font-bold" style={{ color: getScoreColor(row.deal_score) }}>
            {row.deal_score}
          </span>
        ) : (
          <span className="text-text-muted">—</span>
        ),
    },
    {
      key: 'duration',
      header: 'Duration',
      align: 'right',
      render: (row) => (
        <span className="text-text-muted">
          {row.duration_seconds ? formatDuration(row.duration_seconds) : '—'}
        </span>
      ),
    },
    {
      key: 'date',
      header: 'Date',
      sortable: true,
      render: (row) => <span className="text-text-muted">{formatDate(row.created_at)}</span>,
    },
    {
      key: 'actions',
      header: '',
      align: 'right',
      render: (row) => (
        <Button
          variant="secondary"
          size="sm"
          onClick={() => router.push(ROUTES.CALL_DETAIL(row.id))}
        >
          Review
        </Button>
      ),
    },
  ]

  return (
    <div className="p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-text-primary">
          Call Reviews
          {total > 0 && (
            <span className="ml-2 text-base font-normal text-text-muted">({total})</span>
          )}
        </h1>
      </div>

      <div className="max-w-sm">
        <Input
          placeholder="Search by deal or rep..."
          leftIcon={<Search size={14} />}
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          className="h-9"
        />
      </div>

      <div className="bg-surface border border-border rounded-lg overflow-hidden">
        <DataTable
          columns={columns}
          data={calls}
          keyField="id"
          isLoading={isLoading}
          emptyTitle="No calls to review"
          emptyDescription="Ended calls will appear here for review"
          emptyIcon={<ClipboardList size={22} />}
        />
      </div>
    </div>
  )
}
