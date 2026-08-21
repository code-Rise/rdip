import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader, SecondaryButton } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { ExportDialog } from "@/components/ExportDialog";
import { Pagination, TableShell } from "@/components/Pagination";
import { usePagination } from "@/hooks/usePagination";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/compliance")({
  component: ComplianceRoute,
});

const FILTERS = ["All", "Expiring Soon", "Expired", "Missing"];

function ComplianceRoute() {
  const navigate = useNavigate();
  const [filter, setFilter] = useState("All");
  const [search, setSearch] = useState("");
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

  const filtered = (rows ?? []).filter((d: any) => {
    if (filter !== "All" && d.status !== filter) return false;
    const q = search.trim().toLowerCase();
    if (!q) return true;
    const name = (byId.get(d.participant_id)?.name ?? "").toLowerCase();
    return name.includes(q) || d.doc_type.toLowerCase().includes(q);
  });
  const { page, setPage, totalPages, pageItems, total, pageSize, start } = usePagination(filtered, 10);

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
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search participant or document type…"
          className="h-9 w-64 rounded border border-[#EBEBEB] bg-white px-2.5 text-sm"
        />
        {FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setFilter(f)}
            className={`h-[30px] rounded-full px-3 text-[15px] ${
              filter === f
                ? "bg-brand text-white"
                : "border border-border bg-white hover:bg-hover-strong"
            }`}
          >
            {f}
          </button>
        ))}
      </div>
      <hr className="border-border" />
      <TableShell>
      <table className="w-full bg-white">
        <thead>
          <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
            <th className="px-14 py-2.5 text-left font-medium">Participant</th>
            <th className="px-3 py-2.5 text-left font-medium">Document type</th>
            <th className="px-3 py-2.5 text-left font-medium">Expires</th>
            <th className="px-14 py-2.5 text-right font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {pageItems.map((d: any, i: number) => (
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
          {total === 0 && (
            <tr>
              <td colSpan={4} className="px-14 py-6 text-ink-muted">
                Nothing here — the roster is complete for this filter.
              </td>
            </tr>
          )}
        </tbody>
      </table>
      <Pagination
        page={page}
        totalPages={totalPages}
        total={total}
        pageSize={pageSize}
        start={start}
        onPrev={() => setPage((p) => p - 1)}
        onNext={() => setPage((p) => p + 1)}
      />
      </TableShell>

      {exporting && (
        <ExportDialog onClose={() => setExporting(false)} defaultReport="compliance_status" />
      )}
    </AppShell>
  );
}
