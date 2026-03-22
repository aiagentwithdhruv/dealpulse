"use client";
import { useEffect, useState } from "react";
import { Card } from "@/components/ui/Card";
import { Badge } from "@/components/ui/Badge";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { adminService } from "@/services/admin";

export default function UsersPage() {
  const [users, setUsers] = useState<any[]>([]);

  useEffect(() => {
    adminService.listUsers().then((res) => setUsers(res.data || []));
  }, []);

  const roleColors: Record<string, string> = {
    admin: "bg-purple-50 text-purple-700",
    manager: "bg-blue-50 text-blue-700",
    rep: "bg-green-50 text-green-700",
    viewer: "bg-gray-100 text-gray-600",
  };

  return (
    <div>
      <PageHeader title="User Management" description="Manage team members and roles" action={<Button>Invite User</Button>} />
      <Card className="divide-y divide-border">
        {users.map((u) => (
          <div key={u.id} className="p-4 flex items-center justify-between">
            <div>
              <p className="text-sm font-medium">{u.display_name}</p>
              <p className="text-xs text-text-muted">{u.email}</p>
            </div>
            <div className="flex items-center gap-2">
              <Badge className={roleColors[u.role] || ""}>{u.role}</Badge>
              <Badge className={u.status === "active" ? "bg-success/10 text-success" : "bg-bg text-text-muted"}>{u.status}</Badge>
            </div>
          </div>
        ))}
        {users.length === 0 && <div className="p-8 text-center text-text-muted text-sm">No users found.</div>}
      </Card>
    </div>
  );
}
