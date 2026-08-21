import { useMemo, useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { Pagination, TableShell } from "@/components/Pagination";
import { usePagination } from "@/hooks/usePagination";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/participants")({
  component: ParticipantsRoute,
});

function ParticipantsRoute() {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [typeFilter, setTypeFilter] = useState("All types");
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });
  const { data: integrations } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiGet("/integrations"),
  });
  const { data: issues } = useQuery({ queryKey: ["issues"], queryFn: () => apiGet("/issues") });
  const { data: docsRoster } = useQuery({
    queryKey: ["documents", "roster"],
    queryFn: () => apiGet("/documents/roster"),
  });

  const integrationByParticipant = new Map<number, any>(
    (integrations ?? []).map((r: any) => [r.participant_id, r]),
  );

  const types = useMemo(
    () => ["All types", ...new Set<string>((participants ?? []).map((p: any) => p.type))],
    [participants],
  );

  const filtered = (participants ?? []).filter((p: any) => {
    if (typeFilter !== "All types" && p.type !== typeFilter) return false;
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return p.name.toLowerCase().includes(q) || p.code.toLowerCase().includes(q);
  });

  const { page, setPage, totalPages, pageItems, total, pageSize, start } = usePagination(filtered, 10);

  return (
    <AppShell crumb="Participants">
      <PageHeader
        title="Participants"
        description={`${participants?.length ?? 0} institutions reporting into RDIP.`}
      />
      <div className="flex flex-wrap items-center gap-2 px-14 pb-5">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search name or code…"
          className="h-9 w-64 rounded border border-[#EBEBEB] bg-white px-2.5 text-sm"
        />
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="h-9 rounded border border-[#EBEBEB] bg-white px-2 cursor-pointer"
        >
          {types.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </div>
      <hr className="border-border" />
      <TableShell>
        <table className="w-full">
          <thead>
            <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
              <th className="px-14 py-2.5 text-left font-medium">Participant</th>
              <th className="px-3 py-2.5 text-left font-medium">Code</th>
              <th className="px-3 py-2.5 text-left font-medium">Type</th>
              <th className="px-3 py-2.5 text-left font-medium">Integration</th>
              <th className="px-3 py-2.5 text-right font-medium">Docs to chase</th>
              <th className="px-14 py-2.5 text-right font-medium">Open issues</th>
            </tr>
          </thead>
          <tbody>
            {pageItems.map((p: any) => {
              const integration = integrationByParticipant.get(p.id);
              const docsToChase = (docsRoster ?? []).filter(
                (d: any) => d.participant_id === p.id,
              ).length;
              const openIssues = (issues ?? []).filter(
                (i: any) =>
                  i.participant_id === p.id && (i.status === "Open" || i.status === "In Progress"),
              ).length;
              return (
                <tr
                  key={p.id}
                  onClick={() =>
                    navigate({ to: "/participant", search: { id: String(p.id) } as any })
                  }
                  className="cursor-pointer border-b border-border-soft hover:bg-hover"
                >
                  <td className="px-14 py-3.5 font-medium">{p.name}</td>
                  <td className="px-3 py-3.5 font-mono text-xs text-ink-muted">{p.code}</td>
                  <td className="px-3 py-3.5 text-ink-muted">{p.type}</td>
                  <td className="px-3 py-3.5">
                    {integration && <StatusBadge value={integration.status} />}
                  </td>
                  <td className="px-3 py-3.5 text-right text-ink-muted">
                    {docsToChase === 0 ? "Complete" : `${docsToChase} to chase`}
                  </td>
                  <td className="px-14 py-3.5 text-right font-mono text-xs">{openIssues}</td>
                </tr>
              );
            })}
            {total === 0 && (
              <tr>
                <td colSpan={6} className="px-14 py-6 text-ink-muted">
                  No participants match this filter.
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
    </AppShell>
  );
}
