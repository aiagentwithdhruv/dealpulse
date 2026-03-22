"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { leadsService } from "@/services/leads";

export default function LeadsPage() {
  const [leads, setLeads] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    leadsService.list().then((res) => { setLeads(res.data || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Leads" description="Manage and score your sales leads" action={<Button>New Lead</Button>} />
      {loading ? (
        <div className="space-y-3">{[...Array(5)].map((_, i) => <Card key={i} className="animate-pulse h-16" />)}</div>
      ) : leads.length === 0 ? (
        <Card className="p-8 text-center"><p className="text-text-muted">No leads yet.</p></Card>
      ) : (
        <div className="space-y-2">
          {leads.map((lead) => (
            <Link key={lead.id} href={`/dashboard/leads/${lead.id}`}>
              <Card className="p-4 hover:border-brand/30 transition-colors cursor-pointer">
                <div className="flex items-center justify-between">
                  <div>
                    <h3 className="text-sm font-semibold">{lead.first_name} {lead.last_name || ""}</h3>
                    <p className="text-xs text-text-muted">{lead.company_name || "No company"} · {lead.source || "Unknown source"}</p>
                  </div>
                  <div className="flex items-center gap-3">
                    <Badge className={lead.score >= 80 ? "bg-success/10 text-success" : lead.score >= 50 ? "bg-brand/10 text-brand" : "bg-bg text-text-muted"}>
                      Score: {lead.score}
                    </Badge>
                    <Badge>{lead.status}</Badge>
                  </div>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
