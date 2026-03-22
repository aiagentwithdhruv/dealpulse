"use client";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";

export default function IntegrationsPage() {
  const integrations = [
    { name: "Salesforce", description: "Bidirectional deal and contact sync", status: "Phase 2" },
    { name: "HubSpot", description: "Auto-sync deals, contacts, and activities", status: "Phase 2" },
    { name: "Zoho CRM", description: "Full CRM integration with field mapping", status: "Phase 2" },
  ];

  return (
    <div>
      <PageHeader title="Integrations" description="Connect your CRM and tools" />
      <div className="space-y-3">
        {integrations.map((i) => (
          <Card key={i.name} className="p-5 flex items-center justify-between">
            <div>
              <h3 className="text-sm font-semibold">{i.name}</h3>
              <p className="text-xs text-text-muted">{i.description}</p>
            </div>
            <Button variant="secondary" disabled>{i.status}</Button>
          </Card>
        ))}
      </div>
    </div>
  );
}
