import { useState } from "react";
import { createFileRoute, useSearch } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell, PageHeader, PrimaryButton } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal, Field, inputClass } from "@/components/Modal";
import { Pagination, TableShell } from "@/components/Pagination";
import { usePagination } from "@/hooks/usePagination";
import { useAuth } from "@/context/AuthContext";
import { apiGet, apiPatch, apiPost } from "@/lib/api";

export const Route = createFileRoute("/issues")({
  component: IssuesRoute,
});

const SEVERITIES = ["Critical", "High", "Medium", "Low"];
const STATUSES = ["Open", "In Progress", "Resolved", "Closed"];

function IssuesRoute() {
  const search = useSearch({ strict: false }) as { mine?: string; severity?: string };
  const { user } = useAuth();
  const queryClient = useQueryClient();
  const [creating, setCreating] = useState(false);
  const [text, setText] = useState("");
  const [severityFilter, setSeverityFilter] = useState(search.severity ?? "All");
  const [statusFilter, setStatusFilter] = useState("All");

  const { data: allIssues } = useQuery({ queryKey: ["issues"], queryFn: () => apiGet("/issues") });
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });
  const byId = new Map<number, any>((participants ?? []).map((p: any) => [p.id, p]));

  const mine = search.mine === "1";
  const rows = (allIssues ?? []).filter((i: any) => {
    if (mine && i.assignee !== (user?.fullName ?? "")) return false;
    if (severityFilter !== "All" && i.severity !== severityFilter) return false;
    if (statusFilter !== "All" && i.status !== statusFilter) return false;
    const q = text.trim().toLowerCase();
    if (q) {
      const participantName = (byId.get(i.participant_id)?.name ?? "").toLowerCase();
      if (!i.description.toLowerCase().includes(q) && !participantName.includes(q)) return false;
    }
    return true;
  });
  const { page, setPage, totalPages, pageItems, total, pageSize, start } = usePagination(rows, 10);

  const updateStatus = useMutation({
    mutationFn: ({ id, status }: { id: number; status: string }) =>
      apiPatch(`/issues/${id}`, { status }),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["issues"] }),
  });

  return (
    <AppShell crumb={mine ? "My issues" : "Issues"}>
      <PageHeader
        title={mine ? "My issues" : "Issues"}
        description={
          mine
            ? "Assigned to you across every participant."
            : "Raised against participants, tracked to resolution."
        }
        actions={<PrimaryButton onClick={() => setCreating(true)}>New issue</PrimaryButton>}
      />
      <div className="flex flex-wrap items-center gap-2 px-14 pb-5">
        <input
          value={text}
          onChange={(e) => setText(e.target.value)}
          placeholder="Search description or participant…"
          className="h-9 w-64 rounded border border-[#EBEBEB] bg-white px-2.5 text-sm"
        />
        <select
          value={severityFilter}
          onChange={(e) => setSeverityFilter(e.target.value)}
          className="h-9 rounded border border-[#EBEBEB] bg-white px-2 cursor-pointer"
        >
          <option value="All">All severities</option>
          {SEVERITIES.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
        <select
          value={statusFilter}
          onChange={(e) => setStatusFilter(e.target.value)}
          className="h-9 rounded border border-[#EBEBEB] bg-white px-2 cursor-pointer"
        >
          <option value="All">All statuses</option>
          {STATUSES.map((s) => (
            <option key={s}>{s}</option>
          ))}
        </select>
      </div>
      <hr className="border-border" />
      <TableShell>
      <table className="w-full bg-white">
        <thead>
          <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
            <th className="px-14 py-2.5 text-left font-medium">Issue</th>
            <th className="px-3 py-2.5 text-left font-medium">Participant</th>
            <th className="px-3 py-2.5 text-left font-medium">Severity</th>
            <th className="px-3 py-2.5 text-left font-medium">Assignee</th>
            <th className="px-3 py-2.5 text-left font-medium">Due</th>
            <th className="px-14 py-2.5 text-right font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {pageItems.map((i: any) => (
            <tr key={i.id} className="border-b border-border-soft hover:bg-hover">
              <td className="px-14 py-3.5">{i.description}</td>
              <td className="px-3 py-3.5 text-ink-muted">
                {byId.get(i.participant_id)?.name ?? i.participant_id}
              </td>
              <td className="px-3 py-3.5">
                <StatusBadge value={i.severity} />
              </td>
              <td className="px-3 py-3.5 text-ink-muted">{i.assignee || "Unassigned"}</td>
              <td className="px-3 py-3.5 text-ink-muted">{i.due_date ?? "—"}</td>
              <td className="px-14 py-3.5 text-right">
                <select
                  className="rounded border border-border bg-white px-2 py-1 text-xs"
                  value={i.status}
                  onChange={(e) => updateStatus.mutate({ id: i.id, status: e.target.value })}
                >
                  {STATUSES.map((s) => (
                    <option key={s}>{s}</option>
                  ))}
                </select>
              </td>
            </tr>
          ))}
          {total === 0 && (
            <tr>
              <td colSpan={6} className="px-14 py-6 text-ink-muted">
                {mine ? "Nothing assigned to you." : "No issues match this filter."}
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

      {creating && (
        <CreateIssueDialog
          participants={participants ?? []}
          onClose={() => setCreating(false)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["issues"] })}
        />
      )}
    </AppShell>
  );
}

function CreateIssueDialog({
  participants,
  onClose,
  onSaved,
}: {
  participants: any[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const [participantId, setParticipantId] = useState(participants[0]?.id ?? "");
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState("Medium");
  const [assignee, setAssignee] = useState("");
  const [due, setDue] = useState("");
  const mutation = useMutation({
    mutationFn: () =>
      apiPost("/issues", {
        participant_id: Number(participantId),
        description,
        severity,
        assignee,
        due_date: due || null,
      }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title="New issue" onClose={onClose}>
      <Field label="Participant">
        <select
          className={inputClass}
          value={participantId}
          onChange={(e) => setParticipantId(e.target.value)}
        >
          {participants.map((p) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </Field>
      <Field label="What needs following up">
        <textarea
          className={`${inputClass} h-24 py-2`}
          value={description}
          onChange={(e) => setDescription(e.target.value)}
        />
      </Field>
      <div className="mb-4 flex gap-3">
        <Field label="Severity">
          <select
            className={inputClass}
            value={severity}
            onChange={(e) => setSeverity(e.target.value)}
          >
            {SEVERITIES.map((s) => (
              <option key={s}>{s}</option>
            ))}
          </select>
        </Field>
        <Field label="Due">
          <input
            type="date"
            className={inputClass}
            value={due}
            onChange={(e) => setDue(e.target.value)}
          />
        </Field>
      </div>
      <Field label="Assignee">
        <input
          className={inputClass}
          value={assignee}
          onChange={(e) => setAssignee(e.target.value)}
          placeholder="Full name"
        />
      </Field>
      <PrimaryButton
        className="w-full justify-center"
        onClick={() => mutation.mutate()}
        disabled={!description.trim() || mutation.isPending}
      >
        Raise issue
      </PrimaryButton>
    </Modal>
  );
}
