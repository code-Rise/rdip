import { useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { Pagination, TableShell } from "@/components/Pagination";
import { usePagination } from "@/hooks/usePagination";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/submissions")({
  component: SubmissionsRoute,
});

const RESULT_FILTERS = ["All", "Passed", "Failed"];

function SubmissionsRoute() {
  const navigate = useNavigate();
  const [search, setSearch] = useState("");
  const [resultFilter, setResultFilter] = useState("All");
  const { data: roster } = useQuery({
    queryKey: ["submissions", "roster"],
    queryFn: () => apiGet("/submissions/roster"),
  });

  const matchesSearch = (r: any) => {
    const q = search.trim().toLowerCase();
    if (!q) return true;
    return r.participant_name.toLowerCase().includes(q) || r.participant_code.toLowerCase().includes(q);
  };

  const reported = (roster ?? []).filter(
    (r: any) =>
      r.submission_count > 0 &&
      matchesSearch(r) &&
      (resultFilter === "All" || r.last_result === resultFilter),
  );
  const neverReported = (roster ?? []).filter((r: any) => r.submission_count === 0 && matchesSearch(r));

  const { page, setPage, totalPages, pageItems, total, pageSize, start } = usePagination(reported, 10);

  return (
    <AppShell crumb="Submissions">
      <PageHeader
        title="Submissions"
        description="Every participant that has reported, and their most recent submission."
      />
      <div className="flex flex-wrap items-center gap-2 px-14 pb-5">
        <input
          value={search}
          onChange={(e) => setSearch(e.target.value)}
          placeholder="Search name or code…"
          className="h-9 w-64 rounded border border-[#EBEBEB] bg-white px-2.5 text-sm"
        />
        {RESULT_FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setResultFilter(f)}
            className={`h-9 rounded-full px-3 text-[13px] ${
              resultFilter === f ? "bg-brand text-white" : "border border-border bg-white hover:bg-hover-strong"
            }`}
          >
            {f}
          </button>
        ))}
      </div>
      <hr className="border-border" />
      <TableShell>
        <table className="w-full">
          <thead>
            <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
              <th className="px-14 py-2.5 text-left font-medium">Participant</th>
              <th className="px-3 py-2.5 text-left font-medium">Last period reported</th>
              <th className="px-3 py-2.5 text-left font-medium">Last submitted</th>
              <th className="px-3 py-2.5 text-left font-medium">Result</th>
              <th className="px-14 py-2.5 text-right font-medium">Total on file</th>
            </tr>
          </thead>
          <tbody>
            {pageItems.map((r: any) => (
              <tr
                key={r.participant_id}
                onClick={() =>
                  navigate({
                    to: "/participant",
                    search: { id: String(r.participant_id), tab: "Submissions" } as any,
                  })
                }
                className="cursor-pointer border-b border-border-soft hover:bg-hover"
              >
                <td className="px-14 py-3.5">
                  <div className="font-medium">{r.participant_name}</div>
                  <div className="font-mono text-[11px] text-ink-muted">{r.participant_code}</div>
                </td>
                <td className="px-3 py-3.5 text-ink-muted">{r.last_period}</td>
                <td className="px-3 py-3.5 text-ink-muted">
                  {new Date(r.last_uploaded_at).toLocaleString()}
                </td>
                <td className="px-3 py-3.5">
                  <StatusBadge value={r.last_result} />
                </td>
                <td className="px-14 py-3.5 text-right font-mono text-xs">{r.submission_count}</td>
              </tr>
            ))}
            {total === 0 && (
              <tr>
                <td colSpan={5} className="px-14 py-6 text-ink-muted">
                  No submissions match this filter.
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

      {neverReported.length > 0 && (
        <div>
          <div className="px-14 pb-3.5 pt-8">
            <h2 className="text-lg font-semibold">Never reported</h2>
          </div>
          <table className="w-full border-t border-border">
            <tbody>
              {neverReported.map((r: any) => (
                <tr
                  key={r.participant_id}
                  onClick={() =>
                    navigate({ to: "/participant", search: { id: String(r.participant_id) } as any })
                  }
                  className="cursor-pointer border-b border-border-soft hover:bg-hover"
                >
                  <td className="px-14 py-3.5">
                    <div className="font-medium">{r.participant_name}</div>
                    <div className="font-mono text-[11px] text-ink-muted">{r.participant_code}</div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </AppShell>
  );
}
