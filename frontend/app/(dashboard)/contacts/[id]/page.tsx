"use client";
import { useEffect, useState } from "react";
import { useParams } from "next/navigation";
import { Card } from "@/components/ui/Card";
import { PageHeader } from "@/components/layout/PageHeader";
import { contactsService } from "@/services/contacts";

export default function ContactDetailPage() {
  const { id } = useParams();
  const [contact, setContact] = useState<any>(null);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    contactsService.get(id as string).then((res) => { setContact(res.data); setLoading(false); }).catch(() => setLoading(false));
  }, [id]);

  if (loading) return <Card className="animate-pulse h-64" />;
  if (!contact) return <Card className="p-8 text-center"><p>Contact not found</p></Card>;

  return (
    <div>
      <PageHeader title={`${contact.first_name} ${contact.last_name || ""}`} description={contact.company_name || ""} />
      <Card className="p-5">
        <div className="space-y-2 text-sm">
          <p><span className="text-text-muted">Email:</span> {contact.email || "—"}</p>
          <p><span className="text-text-muted">Phone:</span> {contact.phone || "—"}</p>
          <p><span className="text-text-muted">Title:</span> {contact.title || "—"}</p>
          <p><span className="text-text-muted">LinkedIn:</span> {contact.linkedin_url || "—"}</p>
        </div>
      </Card>
    </div>
  );
}
