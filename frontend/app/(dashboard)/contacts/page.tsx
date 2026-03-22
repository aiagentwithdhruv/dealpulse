"use client";
import { useEffect, useState } from "react";
import Link from "next/link";
import { Card } from "@/components/ui/Card";
import { Button } from "@/components/ui/Button";
import { PageHeader } from "@/components/layout/PageHeader";
import { contactsService } from "@/services/contacts";

export default function ContactsPage() {
  const [contacts, setContacts] = useState<any[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    contactsService.list().then((res) => { setContacts(res.data || []); setLoading(false); }).catch(() => setLoading(false));
  }, []);

  return (
    <div>
      <PageHeader title="Contacts" description="People associated with your deals and leads" action={<Button>Add Contact</Button>} />
      {loading ? <Card className="animate-pulse h-32" /> : contacts.length === 0 ? (
        <Card className="p-8 text-center"><p className="text-text-muted">No contacts yet.</p></Card>
      ) : (
        <div className="grid grid-cols-2 gap-3">
          {contacts.map((c) => (
            <Link key={c.id} href={`/dashboard/contacts/${c.id}`}>
              <Card className="p-4 hover:border-brand/30 transition-colors cursor-pointer">
                <h3 className="text-sm font-semibold">{c.first_name} {c.last_name || ""}</h3>
                <p className="text-xs text-text-muted">{c.company_name || ""} {c.title ? `· ${c.title}` : ""}</p>
                <p className="text-xs text-text-muted mt-1">{c.email || ""}</p>
              </Card>
            </Link>
          ))}
        </div>
      )}
    </div>
  );
}
