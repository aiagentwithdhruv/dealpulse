"use client";

import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { PageHeader } from "@/components/layout/PageHeader";
import { dealsService } from "@/services/deals";

export default function DealDetailPage() {
  const { id } = useParams();
  const [deal, setDeal] = useState<any>(null);
  const [score, setScore] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    Promise.all([
      dealsService.get(id as string),
      dealsService.getScore(id as string).catch(() => null),
    ]).then(([dealRes, scoreRes]) => {
      setDeal(dealRes.data);
      setScore(scoreRes?.data);
      setLoading(false);
    });
  }, [id]);

  if (loading) return <div className="animate-pulse"><Card className="h-64" /></div>;
  if (!deal) return <Card className="p-8 text-center"><p>Deal not found</p></Card>;

  return (
    <div>
      <PageHeader title={deal.title} description={`${deal.company_name} · ${deal.stage}`} />

      <div className="grid grid-cols-4 gap-4 mb-6">
        <Card className="p-4"><p className="text-sm text-text-muted">Value</p><p className="text-xl font-bold">${(deal.value || 0).toLocaleString()}</p></Card>
        <Card className="p-4"><p className="text-sm text-text-muted">Score</p><p className={`text-xl font-bold ${deal.current_score >= 60 ? "text-success" : "text-warning"}`}>{deal.current_score}</p></Card>
        <Card className="p-4"><p className="text-sm text-text-muted">Calls</p><p className="text-xl font-bold">{deal.total_calls || 0}</p></Card>
        <Card className="p-4"><p className="text-sm text-text-muted">Trend</p><p className="text-xl font-bold capitalize">{deal.score_trend}</p></Card>
      </div>

      {score?.factors && (
        <Card className="p-5 mb-6">
          <h3 className="text-lg font-semibold mb-4">Score Breakdown</h3>
          <div className="space-y-3">
            {Object.entries(score.factors).map(([key, factor]: [string, any]) => (
              <div key={key} className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium capitalize">{key.replace("_", " ")}</p>
                  <p className="text-xs text-text-muted">{factor.signals?.join(", ")}</p>
                </div>
                <div className="flex items-center gap-3">
                  <div className="w-24 h-2 bg-bg rounded-full overflow-hidden">
                    <div className="h-full bg-brand rounded-full" style={{ width: `${factor.score}%` }} />
                  </div>
                  <span className="text-sm font-medium w-8 text-right">{factor.score}</span>
                </div>
              </div>
            ))}
          </div>
        </Card>
      )}

      {deal.risk_factors?.length > 0 && (
        <Card className="p-5 border-error/20">
          <h3 className="text-lg font-semibold text-error mb-2">Risk Factors</h3>
          <ul className="space-y-1">
            {deal.risk_factors.map((r: string, i: number) => (
              <li key={i} className="text-sm text-text-muted flex gap-2"><span className="text-error">!</span>{r}</li>
            ))}
          </ul>
        </Card>
      )}
    </div>
  );
}
