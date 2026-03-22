"use client";

import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { analyticsService } from "@/services/analytics";

interface DashboardData {
  pipeline?: { total_deals: number; total_value: number; at_risk_count: number; deals_by_stage: Record<string, number> };
  calls?: { total_calls: number; avg_duration_minutes: number; avg_objections_per_call: number; suggestion_acceptance_rate: number };
  scores?: { avg_deal_score: number };
}

export default function DashboardPage() {
  const [data, setData] = useState<DashboardData>({});
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsService.dashboard("30d").then((res) => {
      setData(res.data || {});
      setLoading(false);
    }).catch(() => setLoading(false));
  }, []);

  const metrics = [
    { label: "Active Deals", value: data.pipeline?.total_deals || 0, color: "text-brand" },
    { label: "Pipeline Value", value: `$${((data.pipeline?.total_value || 0) / 1000).toFixed(0)}K`, color: "text-text-primary" },
    { label: "Total Calls", value: data.calls?.total_calls || 0, color: "text-brand" },
    { label: "Avg Deal Score", value: data.scores?.avg_deal_score || 0, color: "text-success" },
    { label: "At Risk Deals", value: data.pipeline?.at_risk_count || 0, color: "text-error" },
    { label: "Coaching Acceptance", value: `${((data.calls?.suggestion_acceptance_rate || 0) * 100).toFixed(0)}%`, color: "text-brand" },
  ];

  return (
    <div>
      <PageHeader title="Dashboard" description="Sales intelligence overview for the last 30 days" />

      {loading ? (
        <div className="grid grid-cols-3 gap-4">
          {[...Array(6)].map((_, i) => (
            <Card key={i} className="animate-pulse h-24" />
          ))}
        </div>
      ) : (
        <>
          <div className="grid grid-cols-3 gap-4 mb-8">
            {metrics.map((m) => (
              <Card key={m.label} className="p-5">
                <p className="text-sm text-text-muted">{m.label}</p>
                <p className={`text-2xl font-bold mt-1 ${m.color}`}>{m.value}</p>
              </Card>
            ))}
          </div>

          <div className="grid grid-cols-2 gap-6">
            <Card className="p-5">
              <h3 className="text-lg font-semibold text-text-primary mb-4">Pipeline by Stage</h3>
              <div className="space-y-3">
                {Object.entries(data.pipeline?.deals_by_stage || {}).map(([stage, count]) => (
                  <div key={stage} className="flex items-center justify-between">
                    <span className="text-sm text-text-muted capitalize">{stage.replace("_", " ")}</span>
                    <div className="flex items-center gap-2">
                      <div className="w-32 h-2 bg-bg rounded-full overflow-hidden">
                        <div
                          className="h-full bg-brand rounded-full"
                          style={{ width: `${Math.min((count / (data.pipeline?.total_deals || 1)) * 100, 100)}%` }}
                        />
                      </div>
                      <span className="text-sm font-medium w-8 text-right">{count}</span>
                    </div>
                  </div>
                ))}
              </div>
            </Card>

            <Card className="p-5">
              <h3 className="text-lg font-semibold text-text-primary mb-4">Call Metrics</h3>
              <div className="space-y-4">
                <div className="flex justify-between">
                  <span className="text-sm text-text-muted">Avg Duration</span>
                  <span className="text-sm font-medium">{data.calls?.avg_duration_minutes?.toFixed(1) || 0} min</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-text-muted">Avg Objections/Call</span>
                  <span className="text-sm font-medium">{data.calls?.avg_objections_per_call?.toFixed(1) || 0}</span>
                </div>
                <div className="flex justify-between">
                  <span className="text-sm text-text-muted">Coaching Acceptance Rate</span>
                  <span className="text-sm font-medium">{((data.calls?.suggestion_acceptance_rate || 0) * 100).toFixed(0)}%</span>
                </div>
              </div>
            </Card>
          </div>
        </>
      )}
    </div>
  );
}
