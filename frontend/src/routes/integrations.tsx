import { useMemo, useState } from "react";
import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell, PageHeader, PrimaryButton, SecondaryButton } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal, Field, inputClass } from "@/components/Modal";
import { Pagination, TableShell } from "@/components/Pagination";
import { usePagination } from "@/hooks/usePagination";
import { apiGet, apiPatch } from "@/lib/api";

export const Route = createFileRoute("/integrations")({
  component: IntegrationsRoute,
});

const STATUS_FILTERS = ["All", "Connected", "Degraded", "Disconnected", "Maintenance"];

function IntegrationsRoute() {
  const navigate = useNavigate();
  const [statusFilter, setStatusFilter] = useState("All");
  const [typeFilter, setTypeFilter] = useState("All types");
  const [statusTarget, setStatusTarget] = useState<any | null>(null);
  const queryClient = useQueryClient();

  const { data: rows } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiGet("/integrations"),
  });
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });

  const typeByCode = new Map<string, string>(
    (participants ?? []).map((p: any) => [p.code, p.type]),
  );
  const types = useMemo<string[]>(
    () => ["All types", ...new Set<string>((participants ?? []).map((p: any) => p.type))],
    [participants],
  );

  const filtered = (rows ?? []).filter((r: any) => {
    if (statusFilter !== "All" && r.status !== statusFilter) return false;
    if (typeFilter !== "All types" && typeByCode.get(r.participant_code) !== typeFilter)
      return false;
    return true;
  });
  const { page, setPage, totalPages, pageItems, total, pageSize, start } = usePagination(filtered, 10);

  return (
    <AppShell crumb="Integrations monitor">
      <PageHeader
        title="Integrations monitor"
        description="Who is exchanging data with RSwitch right now."
      />
      <div className="flex flex-wrap items-center gap-2 px-14 pb-5">
        {STATUS_FILTERS.map((f) => (
          <button
            key={f}
            onClick={() => setStatusFilter(f)}
            className={`h-[30px] rounded-full px-3 text-[15px] ${
              statusFilter === f
                ? "bg-brand text-white"
                : "border border-border bg-white hover:bg-hover-strong"
            }`}
          >
            {f}
          </button>
        ))}
        <select
          value={typeFilter}
          onChange={(e) => setTypeFilter(e.target.value)}
          className="ml-2 h-[30px] rounded border border-[#EBEBEB] bg-white px-2 cursor-pointer"
        >
          {types.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </div>
      <hr className="border-border" />
      <div className="flex items-center gap-3 border-b border-border bg-white px-14 py-3.5 text-[15px] text-ink-muted">
        A schedule check runs automatically and flags a participant when their expected submission
        doesn't arrive on time. This is a schedule comparison, not anomaly detection.
      </div>
      <TableShell>
      <table className="w-full bg-white">
        <thead>
          <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
            <th className="px-14 py-2.5 text-left font-medium">Participant</th>
            <th className="px-3 py-2.5 text-left font-medium">Status</th>
            <th className="px-3 py-2.5 text-left font-medium">Note</th>
            <th className="px-3 py-2.5 text-left font-medium">Source</th>
            <th className="px-3 py-2.5 text-left font-medium">Last updated</th>
            <th className="px-14 py-2.5 text-right font-medium" />
          </tr>
        </thead>
        <tbody>
          {pageItems.map((r: any) => (
            <tr key={r.id} className="border-b border-border-soft hover:bg-hover">
              <td className="px-14 py-3.5">
                <button
                  onClick={() =>
                    navigate({
                      to: "/participant",
                      search: { id: String(r.participant_id) } as any,
                    })
                  }
                  className="font-medium hover:underline"
                >
                  {r.participant_name}
                </button>
                <div className="font-mono text-[13px] text-ink-muted">{r.participant_code}</div>
              </td>
              <td className="px-3 py-3.5">
                <StatusBadge value={r.status} />
              </td>
              <td className="max-w-[340px] px-3 py-3.5 text-ink-muted">{r.note}</td>
              <td className="px-3 py-3.5 text-[15px] text-ink-muted">{r.source}</td>
              <td className="px-3 py-3.5 text-[15px] text-ink-muted">
                {new Date(r.updated_at).toLocaleString()}
              </td>
              <td className="px-14 py-3.5 text-right">
                <SecondaryButton className="h-[30px] px-2.5" onClick={() => setStatusTarget(r)}>
                  Set status
                </SecondaryButton>
              </td>
            </tr>
          ))}
          {total === 0 && (
            <tr>
              <td colSpan={6} className="px-14 py-6 text-ink-muted">
                No integrations match this filter.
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

      {statusTarget && (
        <SetStatusDialog
          row={statusTarget}
          onClose={() => setStatusTarget(null)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["integrations"] })}
        />
      )}
    </AppShell>
  );
}

const STATUS_OPTIONS = ["Connected", "Degraded", "Disconnected", "Maintenance"];

function SetStatusDialog({
  row,
  onClose,
  onSaved,
}: {
  row: any;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [status, setStatus] = useState(row.status);
  const [note, setNote] = useState("");
  const mutation = useMutation({
    mutationFn: () => apiPatch(`/integrations/${row.id}/status`, { status, note }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title={`Set status — ${row.participant_name}`} onClose={onClose}>
      <Field label="Status">
        <select className={inputClass} value={status} onChange={(e) => setStatus(e.target.value)}>
          {STATUS_OPTIONS.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </Field>
      <Field label="What changed, and how you know">
        <textarea
          className={`${inputClass} h-24 py-2`}
          value={note}
          onChange={(e) => setNote(e.target.value)}
        />
      </Field>
      <PrimaryButton
        className="w-full justify-center"
        onClick={() => mutation.mutate()}
        disabled={!note.trim() || mutation.isPending}
      >
        Save status
      </PrimaryButton>
    </Modal>
  );
}
