"use client";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { adminService } from "@/services/admin";

export default function SettingsPage() {
  const [org, setOrg] = useState<any>(null);
  const [aiConfig, setAiConfig] = useState<any>(null);

  useEffect(() => {
    adminService.getOrg().then((res) => setOrg(res.data));
    adminService.getAIConfig().then((res) => setAiConfig(res.data));
  }, []);

  return (
    <div>
      <PageHeader title="Settings" description="Organization and AI configuration" />
      <div className="space-y-6">
        <Card className="p-5">
          <h3 className="text-lg font-semibold mb-4">Organization</h3>
          <div className="space-y-2 text-sm">
            <p><span className="text-text-muted">Name:</span> {org?.name || "—"}</p>
            <p><span className="text-text-muted">Plan:</span> {org?.plan || "starter"}</p>
            <p><span className="text-text-muted">Max Seats:</span> {org?.max_seats || 5}</p>
            <p><span className="text-text-muted">Max Calls/Month:</span> {org?.max_calls_per_month || 500}</p>
          </div>
        </Card>

        {aiConfig && (
          <Card className="p-5">
            <h3 className="text-lg font-semibold mb-4">AI Configuration</h3>
            <div className="space-y-3 text-sm">
              <div className="flex justify-between"><span className="text-text-muted">Objection Detection</span><span>{aiConfig.objection_detection?.enabled ? "Enabled" : "Disabled"}</span></div>
              <div className="flex justify-between"><span className="text-text-muted">Confidence Threshold</span><span>{aiConfig.objection_detection?.confidence_threshold}</span></div>
              <div className="flex justify-between"><span className="text-text-muted">Coaching Model</span><span>{aiConfig.coaching_suggestions?.model}</span></div>
              <div className="flex justify-between"><span className="text-text-muted">Scoring Method</span><span>{aiConfig.deal_scoring?.method}</span></div>
              <div className="flex justify-between"><span className="text-text-muted">At-Risk Threshold</span><span>{aiConfig.deal_scoring?.at_risk_threshold}</span></div>
            </div>
          </Card>
        )}
      </div>
    </div>
  );
}
