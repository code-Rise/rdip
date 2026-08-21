import { useState } from "react";
import { createFileRoute, useSearch } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell, PageHeader, PrimaryButton } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal, Field, inputClass } from "@/components/Modal";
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

  const { data: allIssues } = useQuery({ queryKey: ["issues"], queryFn: () => apiGet("/issues") });
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });
  const byId = new Map<number, any>((participants ?? []).map((p: any) => [p.id, p]));

  const mine = search.mine === "1";
  const rows = (allIssues ?? []).filter((i: any) => {
    if (mine && i.assignee !== (user?.fullName ?? "")) return false;
    if (search.severity && i.severity !== search.severity) return false;
    return true;
  });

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
      <hr className="border-border" />
      <table className="w-full bg-white">
        <thead>
          <tr className="border-b border-border text-[10px] uppercase tracking-wide text-ink-muted">
            <th className="px-14 py-2.5 text-left font-medium">Issue</th>
            <th className="px-3 py-2.5 text-left font-medium">Participant</th>
            <th className="px-3 py-2.5 text-left font-medium">Severity</th>
            <th className="px-3 py-2.5 text-left font-medium">Assignee</th>
            <th className="px-3 py-2.5 text-left font-medium">Due</th>
            <th className="px-14 py-2.5 text-right font-medium">Status</th>
          </tr>
        </thead>
        <tbody>
          {rows.map((i: any) => (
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
          {rows.length === 0 && (
            <tr>
              <td colSpan={6} className="px-14 py-6 text-ink-muted">
                {mine ? "Nothing assigned to you." : "No issues match this filter."}
              </td>
            </tr>
          )}
        </tbody>
      </table>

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
