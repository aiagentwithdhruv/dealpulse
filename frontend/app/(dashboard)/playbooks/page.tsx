"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { playbooksService } from "@/services/playbooks";

export default function PlaybooksPage() {
  const [playbooks, setPlaybooks] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    playbooksService.list().then((res) => { setPlaybooks(res.data || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Playbooks" description="Sales coaching playbooks and templates" action={<Button>New Playbook</Button>} />
      {loading ? <Card className="animate-pulse h-32" /> : playbooks.length === 0 ? (
        <Card className="p-8 text-center"><p className="text-text-muted">No playbooks yet.</p></Card>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          {playbooks.map((p) => (
            <Link key={p.id} href={`/dashboard/playbooks/${p.id}`}>
              <Card className="p-4 hover:border-brand/30 transition-colors cursor-pointer">
                <div className="flex justify-between items-start">
                  <div>
                    <h3 className="text-sm font-semibold">{p.title}</h3>
                    <p className="text-xs text-text-muted mt-1">{p.description || "No description"}</p>
                  </div>
                  <Badge>{p.playbook_type}</Badge>
                </div>
                <div className="flex gap-4 mt-3 text-xs text-text-muted">
                  <span>Used {p.times_used || 0} times</span>
                  {p.win_rate_when_used && <span>Win rate: {(p.win_rate_when_used * 100).toFixed(0)}%</span>}
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
