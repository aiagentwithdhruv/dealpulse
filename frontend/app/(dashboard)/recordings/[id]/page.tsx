"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { recordingsService } from "@/services/recordings";

export default function RecordingDetailPage() {
  const { id } = useParams();
  const [recording, setRecording] = useState<any>(null);
  const [playbackUrl, setPlaybackUrl] = useState<string | null>(null);

  useEffect(() => {
    recordingsService.get(id as string).then((res) => setRecording(res.data));
    recordingsService.getPlayback(id as string).then((res) => setPlaybackUrl(res.data?.url));
  }, [id]);

  return (
    <div>
      <PageHeader title="Recording Playback" />
      {playbackUrl && (
        <Card className="p-5 mb-6">
          <audio controls className="w-full" src={playbackUrl}>Your browser does not support audio playback.</audio>
        </Card>
      )}
      <Card className="p-5">
        <h3 className="text-lg font-semibold mb-3">Details</h3>
        <div className="space-y-2 text-sm">
          <p><span className="text-text-muted">Format:</span> {recording?.format || "—"}</p>
          <p><span className="text-text-muted">Duration:</span> {recording?.duration_seconds ? `${Math.round(recording.duration_seconds / 60)} min` : "—"}</p>
          <p><span className="text-text-muted">Size:</span> {recording?.size_bytes ? `${(recording.size_bytes / 1024 / 1024).toFixed(1)} MB` : "—"}</p>
        </div>
      </Card>
    </div>
  );
}
