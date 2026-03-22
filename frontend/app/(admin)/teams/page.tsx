'use client'

import { useEffect, useState } from 'react'
import { GitBranch, Plus, Users } from 'lucide-react'
import { adminService } from '../../../services/admin'
import { Card } from '../../../components/ui/Card'
import { Button } from '../../../components/ui/Button'
import { Modal } from '../../../components/ui/Modal'
import { Input } from '../../../components/ui/Input'
import { EmptyState } from '../../../components/ui/EmptyState'
import { PageSpinner } from '../../../components/ui/Spinner'
import { formatDate } from '../../../lib/utils'
import type { Team } from '../../../types'

export default function TeamsPage() {
  const [teams, setTeams] = useState<Team[]>([])
  const [isLoading, setIsLoading] = useState(true)
  const [showCreateModal, setShowCreateModal] = useState(false)
  const [newTeam, setNewTeam] = useState({ name: '', manager_id: '' })
  const [creating, setCreating] = useState(false)

  const loadTeams = async () => {
    setIsLoading(true)
    try {
      const res = await adminService.listTeams()
      setTeams(res.data)
    } finally {
      setIsLoading(false)
    }
  }

  useEffect(() => {
    loadTeams()
  }, [])

  const handleCreateTeam = async () => {
    if (!newTeam.name) return
    setCreating(true)
    try {
      const res = await adminService.createTeam(newTeam)
      setTeams((prev) => [res.data, ...prev])
      setShowCreateModal(false)
      setNewTeam({ name: '', manager_id: '' })
    } finally {
      setCreating(false)
    }
  }

  if (isLoading) return <PageSpinner />

  return (
    <div className="p-5 space-y-4">
      <div className="flex items-center justify-between">
        <h1 className="text-xl font-bold text-text-primary">
          Teams ({teams.length})
        </h1>
        <Button icon={<Plus size={15} />} onClick={() => setShowCreateModal(true)}>
          Create Team
        </Button>
      </div>

      {teams.length === 0 ? (
        <EmptyState
          icon={<GitBranch size={24} />}
          title="No teams yet"
          description="Create your first team to organize your sales reps"
          action={{ label: 'Create Team', onClick: () => setShowCreateModal(true) }}
        />
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
          {teams.map((team) => (
            <Card key={team.id} padding="md" className="hover:border-brand/40 transition-colors">
              <div className="flex items-start justify-between">
                <div>
                  <div className="flex items-center gap-2">
                    <GitBranch size={15} className="text-brand" />
                    <h3 className="text-sm font-semibold text-text-primary">{team.name}</h3>
                  </div>
                  {team.manager_name && (
                    <p className="text-xs text-text-muted mt-0.5">
                      Manager: {team.manager_name}
                    </p>
                  )}
                </div>
                <Button variant="tertiary" size="sm">Edit</Button>
              </div>
              <div className="flex items-center gap-1.5 mt-3 text-xs text-text-muted">
                <Users size={12} />
                <span>{team.member_count} members</span>
                <span className="ml-2">Created {formatDate(team.created_at, 'MMM yyyy')}</span>
              </div>
            </Card>
          ))}
        </div>
      )}

      <Modal
        isOpen={showCreateModal}
        onClose={() => setShowCreateModal(false)}
        title="Create Team"
        footer={
          <>
            <Button variant="secondary" onClick={() => setShowCreateModal(false)}>
              Cancel
            </Button>
            <Button onClick={handleCreateTeam} loading={creating} disabled={!newTeam.name}>
              Create
            </Button>
          </>
        }
      >
        <div className="space-y-4">
          <Input
            label="Team Name"
            placeholder="Enterprise Sales"
            value={newTeam.name}
            onChange={(e) => setNewTeam({ ...newTeam, name: e.target.value })}
            required
          />
          <Input
            label="Manager (User ID)"
            placeholder="uuid of the manager"
            value={newTeam.manager_id}
            onChange={(e) => setNewTeam({ ...newTeam, manager_id: e.target.value })}
            helperText="The manager will have access to all team calls and analytics"
          />
        </div>
      </Modal>
    </div>
  )
}
