"use client";

import { useEffect, useState } from "react";
import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { dealsService } from "@/services/deals";

const stageColors: Record<string, string> = {
  prospecting: "bg-gray-100 text-gray-600",
  qualification: "bg-blue-50 text-blue-600",
  discovery: "bg-indigo-50 text-indigo-600",
  demo: "bg-purple-50 text-purple-600",
  proposal: "bg-amber-50 text-amber-600",
  negotiation: "bg-orange-50 text-orange-600",
  closed_won: "bg-green-50 text-green-700",
  closed_lost: "bg-red-50 text-red-600",
};

export default function DealsPage() {
  const [deals, setDeals] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    dealsService.list().then((res) => { setDeals(res.data || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Deal Pipeline" description="Track and manage your sales opportunities" action={<Button>New Deal</Button>} />

      {loading ? (
        <div className="space-y-3">{[...Array(5)].map((_, i) => <Card key={i} className="animate-pulse h-20" />)}</div>
      ) : deals.length === 0 ? (
        <Card className="p-8 text-center"><p className="text-text-muted">No deals yet. Create your first deal to get started.</p></Card>
      ) : (
        <div className="space-y-2">
          {deals.map((deal) => (
            <Link key={deal.id} href={`/dashboard/deals/${deal.id}`}>
              <Card className="p-4 hover:border-brand/30 transition-colors cursor-pointer">
                <div className="flex items-center justify-between">
                  <div>
                    <div className="flex items-center gap-3">
                      <h3 className="text-sm font-semibold text-text-primary">{deal.title}</h3>
                      <Badge className={stageColors[deal.stage] || ""}>{deal.stage.replace("_", " ")}</Badge>
                    </div>
                    <p className="text-xs text-text-muted mt-1">{deal.company_name} · {deal.total_calls || 0} calls</p>
                  </div>
                  <div className="text-right">
                    <p className="text-lg font-bold text-text-primary">${(deal.value || 0).toLocaleString()}</p>
                    <div className="flex items-center gap-2 justify-end mt-1">
                      <span className={`text-sm font-medium ${deal.current_score >= 60 ? "text-success" : deal.current_score >= 30 ? "text-warning" : "text-error"}`}>
                        Score: {deal.current_score}
                      </span>
                      <span className="text-xs text-text-muted capitalize">{deal.score_trend}</span>
                    </div>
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
