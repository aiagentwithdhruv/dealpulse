"use client";

import { useEffect, useState } from "react";

export function Header() {
  const [user, setUser] = useState<any>(null);

  useEffect(() => {
    const stored = localStorage.getItem("user");
    if (stored) setUser(JSON.parse(stored));
  }, []);

  return (
    <header className="h-14 bg-surface border-b border-border flex items-center justify-between px-6 fixed top-0 left-60 right-0 z-10">
      <div />
      <div className="flex items-center gap-3">
        <span className="text-sm text-text-muted">{user?.display_name || "User"}</span>
        <span className="inline-flex items-center px-2 py-0.5 rounded-full text-xs font-medium bg-brand/10 text-brand capitalize">
          {user?.role || "rep"}
        </span>
      </div>
    </header>
  );
}
