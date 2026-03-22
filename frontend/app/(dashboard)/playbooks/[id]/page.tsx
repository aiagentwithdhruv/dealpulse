"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { playbooksService } from "@/services/playbooks";

export default function PlaybookDetailPage() {
  const { id } = useParams();
  const [playbook, setPlaybook] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    playbooksService.get(id as string).then((res) => { setPlaybook(res.data); setLoading(false); }).catch(() => setLoading(false));
  }, [id]);

  if (loading) return <Card className="animate-pulse h-64" />;
  if (!playbook) return <Card className="p-8 text-center"><p>Playbook not found</p></Card>;

  return (
    <div>
      <PageHeader title={playbook.title} description={playbook.description || playbook.playbook_type} />
      <div className="space-y-3">
        {(playbook.steps || []).map((step: any, i: number) => (
          <Card key={step.id || i} className="p-4">
            <div className="flex gap-3">
              <span className="flex items-center justify-center w-7 h-7 rounded-full bg-brand/10 text-brand text-sm font-bold">{i + 1}</span>
              <div>
                <h4 className="text-sm font-semibold">{step.title}</h4>
                <p className="text-sm text-text-muted mt-1">{step.content}</p>
              </div>
            </div>
          </Card>
        ))}
      </div>
    </div>
  );
}
