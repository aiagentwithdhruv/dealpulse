"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { PageHeader } from "@/components/layout/PageHeader";
import { callsService } from "@/services/calls";

export default function CallDetailPage() {
  const params = useParams();
  const callId = params.id as string;
  const [call, setCall] = useState<any>(null);
  const [analytics, setAnalytics] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      callsService.get(callId),
      callsService.getAnalytics(callId).catch(() => null),
    ]).then(([callRes, analyticsRes]) => {
      setCall(callRes.data);
      setAnalytics(analyticsRes?.data);
      setLoading(false);
    });
  }, [callId]);

  if (loading) return <div className="animate-pulse"><Card className="h-64" /></div>;
  if (!call) return <Card className="p-8 text-center"><p className="text-text-muted">Call not found</p></Card>;

  return (
    <div>
      <PageHeader title={`Call Detail`} description={`${call.call_type} call — ${call.status}`} />

      <div className="grid grid-cols-3 gap-4 mb-6">
        <Card className="p-4">
          <p className="text-sm text-text-muted">Duration</p>
          <p className="text-xl font-bold">{call.duration_seconds ? `${Math.round(call.duration_seconds / 60)} min` : "—"}</p>
        </Card>
        <Card className="p-4">
          <p className="text-sm text-text-muted">Objections</p>
          <p className="text-xl font-bold">{call.objection_count || 0}</p>
        </Card>
        <Card className="p-4">
          <p className="text-sm text-text-muted">Deal Score</p>
          <p className="text-xl font-bold text-brand">{call.deal_score_at_end ?? "—"}</p>
        </Card>
      </div>

      {analytics && (
        <Card className="p-5 mb-6">
          <h3 className="text-lg font-semibold mb-3">Call Summary</h3>
          <p className="text-sm text-text-muted">{analytics.summary || "Summary pending generation."}</p>

          {analytics.action_items?.length > 0 && (
            <div className="mt-4">
              <h4 className="text-sm font-medium mb-2">Action Items</h4>
              <ul className="space-y-1">
                {analytics.action_items.map((item: any, i: number) => (
                  <li key={i} className="text-sm text-text-muted flex gap-2">
                    <span className="text-brand">•</span>
                    {item.text} <Badge className="text-xs">{item.owner}</Badge>
                  </li>
                ))}
              </ul>
            </div>
          )}
        </Card>
      )}

      <Card className="p-5">
        <h3 className="text-lg font-semibold mb-3">Call Metrics</h3>
        <div className="grid grid-cols-2 gap-4">
          <div>
            <p className="text-sm text-text-muted">Talk-to-Listen Ratio</p>
            <p className="text-lg font-medium">{call.talk_to_listen_ratio?.toFixed(2) || "—"}</p>
          </div>
          <div>
            <p className="text-sm text-text-muted">Suggestions Delivered</p>
            <p className="text-lg font-medium">{call.suggestions_delivered || 0}</p>
          </div>
          <div>
            <p className="text-sm text-text-muted">Suggestions Accepted</p>
            <p className="text-lg font-medium">{call.suggestions_accepted || 0}</p>
          </div>
          <div>
            <p className="text-sm text-text-muted">Disposition</p>
            <p className="text-lg font-medium capitalize">{call.disposition || "—"}</p>
          </div>
        </div>
      </Card>
    </div>
  );
}
