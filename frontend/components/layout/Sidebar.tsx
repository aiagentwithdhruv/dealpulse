"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";

const navItems = [
  { label: "Dashboard", href: "/dashboard", icon: "grid" },
  { label: "Calls", href: "/dashboard/calls", icon: "phone" },
  { label: "Deals", href: "/dashboard/deals", icon: "briefcase" },
  { label: "Leads", href: "/dashboard/leads", icon: "users" },
  { label: "Contacts", href: "/dashboard/contacts", icon: "book" },
  { label: "Analytics", href: "/dashboard/analytics", icon: "chart" },
  { label: "Recordings", href: "/dashboard/recordings", icon: "mic" },
  { label: "Playbooks", href: "/dashboard/playbooks", icon: "file" },
];

const adminItems = [
  { label: "Settings", href: "/admin/settings", icon: "settings" },
  { label: "Users", href: "/admin/users", icon: "user-plus" },
  { label: "Integrations", href: "/admin/integrations", icon: "link" },
];

export function Sidebar() {
  const pathname = usePathname();

  return (
    <aside className="w-60 h-screen bg-surface border-r border-border flex flex-col fixed left-0 top-0">
      <div className="p-4 border-b border-border">
        <h1 className="text-xl font-bold text-brand">DealPulse</h1>
        <p className="text-xs text-text-muted">Sales Intelligence</p>
      </div>

      <nav className="flex-1 py-4 overflow-y-auto">
        <div className="px-3 mb-2">
          <span className="text-xs font-medium text-text-muted uppercase tracking-wider">Main</span>
        </div>
        {navItems.map((item) => {
          const active = pathname === item.href || (item.href !== "/dashboard" && pathname.startsWith(item.href));
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-4 py-2.5 mx-2 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? "bg-brand/10 text-brand"
                  : "text-text-muted hover:bg-bg hover:text-text-primary"
              }`}
            >
              <span className="w-5 h-5 flex items-center justify-center text-xs">{item.icon.charAt(0).toUpperCase()}</span>
              {item.label}
            </Link>
          );
        })}

        <div className="px-3 mt-6 mb-2">
          <span className="text-xs font-medium text-text-muted uppercase tracking-wider">Admin</span>
        </div>
        {adminItems.map((item) => {
          const active = pathname.startsWith(item.href);
          return (
            <Link
              key={item.href}
              href={item.href}
              className={`flex items-center gap-3 px-4 py-2.5 mx-2 rounded-lg text-sm font-medium transition-colors ${
                active
                  ? "bg-brand/10 text-brand"
                  : "text-text-muted hover:bg-bg hover:text-text-primary"
              }`}
            >
              <span className="w-5 h-5 flex items-center justify-center text-xs">{item.icon.charAt(0).toUpperCase()}</span>
              {item.label}
            </Link>
          );
        })}
      </nav>

      <div className="p-4 border-t border-border">
        <button
          onClick={() => { localStorage.clear(); window.location.href = "/login"; }}
          className="text-sm text-text-muted hover:text-error transition-colors"
        >
          Sign Out
        </button>
      </div>
    </aside>
  );
}
