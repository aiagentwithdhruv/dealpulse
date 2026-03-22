"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { recordingsService } from "@/services/recordings";

export default function RecordingsPage() {
  const [recordings, setRecordings] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    recordingsService.list().then((res) => { setRecordings(res.data || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Recordings" description="Call recording library with transcript search" />
      {loading ? <Card className="animate-pulse h-32" /> : recordings.length === 0 ? (
        <Card className="p-8 text-center"><p className="text-text-muted">No recordings yet. Complete a call to see recordings here.</p></Card>
      ) : (
        <div className="space-y-2">
          {recordings.map((r) => (
            <Link key={r.id} href={`/dashboard/recordings/${r.id}`}>
              <Card className="p-4 hover:border-brand/30 transition-colors cursor-pointer">
                <div className="flex justify-between">
                  <div>
                    <p className="text-sm font-medium">Recording {r.id.slice(0, 8)}</p>
                    <p className="text-xs text-text-muted">{r.duration_seconds ? `${Math.round(r.duration_seconds / 60)} min` : "—"} · {r.format}</p>
                  </div>
                  <p className="text-xs text-text-muted">{new Date(r.created_at).toLocaleDateString()}</p>
                </div>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
