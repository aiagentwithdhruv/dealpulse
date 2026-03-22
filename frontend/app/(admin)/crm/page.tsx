'use client'

import { Zap, CheckCircle, XCircle } from 'lucide-react'
import { Card, CardTitle } from '../../../components/ui/Card'
import { Button } from '../../../components/ui/Button'
import { Badge } from '../../../components/ui/Badge'

const CRM_PROVIDERS = [
  {
    id: 'hubspot',
    name: 'HubSpot',
    description: 'Sync deals, contacts, and call notes with HubSpot CRM',
    connected: false,
  },
  {
    id: 'salesforce',
    name: 'Salesforce',
    description: 'Bi-directional sync with Salesforce opportunities and activities',
    connected: false,
  },
  {
    id: 'zoho',
    name: 'Zoho CRM',
    description: 'Sync deals and contacts with Zoho CRM',
    connected: false,
  },
]

export default function CrmPage() {
  return (
    <div className="p-5 space-y-5">
      <div>
        <h1 className="text-xl font-bold text-text-primary">CRM Configuration</h1>
        <p className="text-sm text-text-muted mt-0.5">
          Connect your CRM to sync deals, contacts, and call data automatically.
        </p>
      </div>

      <div className="space-y-4 max-w-2xl">
        {CRM_PROVIDERS.map((provider) => (
          <Card key={provider.id} padding="md">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-bg border border-border flex items-center justify-center shrink-0">
                <Zap size={18} className="text-text-muted" />
              </div>
              <div className="flex-1">
                <div className="flex items-center gap-2">
                  <h3 className="text-sm font-semibold text-text-primary">{provider.name}</h3>
                  <Badge variant={provider.connected ? 'success' : 'muted'}>
                    {provider.connected ? (
                      <>
                        <CheckCircle size={10} />
                        Connected
                      </>
                    ) : (
                      <>
                        <XCircle size={10} />
                        Not connected
                      </>
                    )}
                  </Badge>
                </div>
                <p className="text-xs text-text-muted mt-0.5">{provider.description}</p>
              </div>
              <Button
                variant={provider.connected ? 'secondary' : 'primary'}
                size="sm"
                className="shrink-0"
              >
                {provider.connected ? 'Manage' : 'Connect'}
              </Button>
            </div>
          </Card>
        ))}
      </div>

      <Card header={<CardTitle>Field Mapping</CardTitle>} className="max-w-2xl">
        <div className="space-y-3">
          {[
            { label: 'Deal Stage', dealpulse: 'stage', crm: 'dealstage' },
            { label: 'Deal Score', dealpulse: 'current_score', crm: 'hs_deal_score' },
            { label: 'Next Steps', dealpulse: 'notes', crm: 'next_step_' },
            { label: 'Call Notes', dealpulse: 'call_summary', crm: 'hs_note_body' },
          ].map((m) => (
            <div key={m.label} className="grid grid-cols-3 items-center gap-3">
              <span className="text-xs font-medium text-text-muted">{m.label}</span>
              <div className="px-2 py-1 bg-bg rounded text-xs font-mono text-text-primary text-center">
                {m.dealpulse}
              </div>
              <div className="px-2 py-1 bg-brand/5 rounded text-xs font-mono text-brand text-center border border-brand/20">
                {m.crm}
              </div>
            </div>
          ))}
        </div>
        <p className="text-xs text-text-muted mt-4">
          Connect a CRM above to configure field mappings.
        </p>
      </Card>
    </div>
  )
}
