import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader, SecondaryButton } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { ExportDialog } from "@/components/ExportDialog";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/compliance")({
  component: ComplianceRoute,
});

const FILTERS = ["All", "Expiring Soon", "Expired", "Missing"];

function ComplianceRoute() {
  const navigate = useNavigate();
  const [filter, setFilter] = useState("All");
  const [exporting, setExporting] = useState(false);
  const { data: rows } = useQuery({
    queryKey: ["documents", "roster"],
    queryFn: () => apiGet("/documents/roster"),
  });
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });
  const byId = new Map<number, any>((participants ?? []).map((p: any) => [p.id, p]));

  const filtered = (rows ?? []).filter((d: any) => filter === "All" || d.status === filter);

  return (
    <AppShell crumb="Compliance documents">
      <PageHeader
        title="Compliance documents"
        description="Expiring, expired and missing documents across the whole roster."
        actions={
          <SecondaryButton onClick={() => setExporting(true)}>Export report</SecondaryButton>
        }
      />
      <div className="flex flex-wrap items-center gap-2 px-14 pb-5">
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`h-[30px] rounded-full px-3 text-[13px] ${
              filter === f
                ? "bg-black text-white"
                : "border border-border bg-white hover:bg-hover-strong"
            }`}
          >
            {f}
          </button>
        ))}
      </div>
      <hr className="border-border" />
      <table className="w-full bg-white">
        <thead>
          <tr className="border-b border-border text-[10px] uppercase tracking-wide text-ink-muted">
            <th className="px-14 py-2.5 text-left font-medium">Participant</th>
            <th className="px-3 py-2.5 text-left font-medium">Document type</th>
            <th className="px-3 py-2.5 text-left font-medium">Expires</th>
            <th className="px-14 py-2.5 text-right font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {filtered.map((d: any, i: number) => (
            <tr
              key={i}
              onClick={() =>
                navigate({ to: "/participant", search: { id: String(d.participant_id) } as any })
              }
              className="cursor-pointer border-b border-border-soft hover:bg-hover"
            >
              <td className="px-14 py-3.5 font-medium">
                {byId.get(d.participant_id)?.name ?? d.participant_id}
              </td>
              <td className="px-3 py-3.5">{d.doc_type}</td>
              <td className="px-3 py-3.5 text-ink-muted">
                {d.status === "Missing" ? "—" : d.expiry_date ?? "No expiry"}
              </td>
              <td className="px-14 py-3.5 text-right">
                <StatusBadge value={d.status} />
              </td>
            </tr>
          ))}
          {filtered.length === 0 && (
            <tr>
              <td colSpan={4} className="px-14 py-6 text-ink-muted">
                Nothing here — the roster is complete for this filter.
              </td>
            </tr>
          )}
        </tbody>
      </table>

      {exporting && (
        <ExportDialog onClose={() => setExporting(false)} defaultReport="compliance_status" />
      )}
    </AppShell>
  );
}
