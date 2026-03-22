"use client";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { analyticsService } from "@/services/analytics";

export default function AnalyticsPage() {
  const [data, setData] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    analyticsService.dashboard("30d").then((res) => { setData(res.data); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  if (loading) return <div className="space-y-4">{[...Array(4)].map((_, i) => <Card key={i} className="animate-pulse h-32" />)}</div>;

  return (
    <div>
      <PageHeader title="Analytics" description="Sales performance analytics and insights" />
      <div className="grid grid-cols-2 gap-6">
        <Card className="p-5">
          <h3 className="text-lg font-semibold mb-4">Pipeline Overview</h3>
          <div className="space-y-3">
            <div className="flex justify-between"><span className="text-sm text-text-muted">Total Deals</span><span className="font-medium">{data?.pipeline?.total_deals || 0}</span></div>
            <div className="flex justify-between"><span className="text-sm text-text-muted">Total Value</span><span className="font-medium">${((data?.pipeline?.total_value || 0) / 1000).toFixed(0)}K</span></div>
            <div className="flex justify-between"><span className="text-sm text-text-muted">At Risk</span><span className="font-medium text-error">{data?.pipeline?.at_risk_count || 0}</span></div>
          </div>
        </Card>
        <Card className="p-5">
          <h3 className="text-lg font-semibold mb-4">Call Performance</h3>
          <div className="space-y-3">
            <div className="flex justify-between"><span className="text-sm text-text-muted">Total Calls</span><span className="font-medium">{data?.calls?.total_calls || 0}</span></div>
            <div className="flex justify-between"><span className="text-sm text-text-muted">Avg Duration</span><span className="font-medium">{data?.calls?.avg_duration_minutes?.toFixed(1) || 0} min</span></div>
            <div className="flex justify-between"><span className="text-sm text-text-muted">Coaching Acceptance</span><span className="font-medium">{((data?.calls?.suggestion_acceptance_rate || 0) * 100).toFixed(0)}%</span></div>
          </div>
        </Card>
      </div>
    </div>
  );
}
