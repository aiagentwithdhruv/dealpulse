"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { callsService } from "@/services/calls";

export default function CallsPage() {
  const [calls, setCalls] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    callsService.list().then((res) => {
      setCalls(res.data || []);
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const statusColor: Record<string, string> = {
    active: "bg-success/10 text-success",
    completed: "bg-brand/10 text-brand",
    created: "bg-bg text-text-muted",
    failed: "bg-error/10 text-error",
  };

  return (
    <div>
      <PageHeader
        title="Calls"
        description="View and manage sales calls"
        action={<Button>New Call</Button>}
      />

      {loading ? (
        <div className="space-y-3">{[...Array(5)].map((_, i) => <Card key={i} className="animate-pulse h-16" />)}</div>
      ) : calls.length === 0 ? (
        <Card className="p-8 text-center">
          <p className="text-text-muted">No calls recorded yet. Start a call to see data here.</p>
        </Card>
      ) : (
        <div className="space-y-2">
          {calls.map((call) => (
            <Link key={call.id} href={`/dashboard/calls/${call.id}`}>
              <Card className="p-4 hover:border-brand/30 transition-colors cursor-pointer">
                <div className="flex items-center justify-between">
                  <div className="flex items-center gap-4">
                    <Badge className={statusColor[call.status] || ""}>{call.status}</Badge>
                    <div>
                      <p className="text-sm font-medium text-text-primary">
                        {call.call_type} call
                      </p>
                      <p className="text-xs text-text-muted">
                        {call.duration_seconds ? `${Math.round(call.duration_seconds / 60)} min` : "Pending"}
                        {call.objection_count > 0 && ` · ${call.objection_count} objections`}
                      </p>
                    </div>
                  </div>
                  <div className="text-right">
                    <p className="text-xs text-text-muted">{new Date(call.created_at).toLocaleDateString()}</p>
                    {call.deal_score_at_end !== null && (
                      <p className="text-sm font-medium text-brand">Score: {call.deal_score_at_end}</p>
                    )}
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
