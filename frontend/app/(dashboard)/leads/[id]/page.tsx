"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { leadsService } from "@/services/leads";

export default function LeadDetailPage() {
  const { id } = useParams();
  const [lead, setLead] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    leadsService.get(id as string).then((res) => { setLead(res.data); setLoading(false); }).catch(() => setLoading(false));
  }, [id]);

  if (loading) return <div className="animate-pulse"><Card className="h-64" /></div>;
  if (!lead) return <Card className="p-8 text-center"><p>Lead not found</p></Card>;

  return (
    <div>
      <PageHeader title={`${lead.first_name} ${lead.last_name || ""}`} description={`${lead.company_name || ""} · ${lead.status}`} />
      <div className="grid grid-cols-3 gap-4 mb-6">
        <Card className="p-4"><p className="text-sm text-text-muted">Score</p><p className="text-2xl font-bold text-brand">{lead.score}</p></Card>
        <Card className="p-4"><p className="text-sm text-text-muted">Source</p><p className="text-lg font-medium">{lead.source || "Unknown"}</p></Card>
        <Card className="p-4"><p className="text-sm text-text-muted">Industry</p><p className="text-lg font-medium">{lead.industry || "—"}</p></Card>
      </div>
      <Card className="p-5">
        <h3 className="text-lg font-semibold mb-3">Contact Info</h3>
        <div className="space-y-2 text-sm">
          <p><span className="text-text-muted">Email:</span> {lead.email || "—"}</p>
          <p><span className="text-text-muted">Phone:</span> {lead.phone || "—"}</p>
          <p><span className="text-text-muted">Title:</span> {lead.title || "—"}</p>
          <p><span className="text-text-muted">Company Size:</span> {lead.company_size || "—"}</p>
        </div>
      </Card>
    </div>
  );
}
