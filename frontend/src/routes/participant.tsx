import { useState } from "react";
import { createFileRoute, useNavigate, useSearch } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { AppShell, PrimaryButton, SecondaryButton } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { Modal, Field, inputClass } from "@/components/Modal";
import { Pagination, TableShell } from "@/components/Pagination";
import { usePagination } from "@/hooks/usePagination";
import { useAuth } from "@/context/AuthContext";
import { apiGet, apiPatch, apiPost, apiUpload, downloadDocument, downloadSubmission } from "@/lib/api";

export const Route = createFileRoute("/participant")({
  component: ParticipantProfile,
});

const TABS = ["Overview", "Submissions", "Documents", "Issues"] as const;

function ParticipantProfile() {
  const { id, tab: tabParam } = useSearch({ strict: false }) as { id?: string; tab?: string };
  const { user } = useAuth();
  const navigate = useNavigate();
  const queryClient = useQueryClient();
  const isParticipantAccount = user?.role === "participant";
  // A participant login can only ever be looking at their own record —
  // ignore whatever id is in the URL and use the one from their login.
  const participantId = isParticipantAccount ? user!.participantId! : Number(id);
  const [tab, setTab] = useState<(typeof TABS)[number]>(
    (TABS as readonly string[]).includes(tabParam ?? "") ? (tabParam as (typeof TABS)[number]) : "Overview",
  );
  const [statusDialog, setStatusDialog] = useState(false);
  const [issueDialog, setIssueDialog] = useState(false);
  const [docDialog, setDocDialog] = useState(false);
  const [submissionResultFilter, setSubmissionResultFilter] = useState("All");

  const { data: participant } = useQuery({
    queryKey: ["participant", participantId],
    queryFn: () => apiGet(`/participants/${participantId}`),
    enabled: !!participantId,
  });
  const { data: integrations } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiGet("/integrations"),
  });
  const { data: submissions } = useQuery({
    queryKey: ["submissions", participantId],
    queryFn: () => apiGet(`/submissions?participant_id=${participantId}`),
    enabled: !!participantId,
  });
  const { data: docs } = useQuery({
    queryKey: ["documents", participantId],
    queryFn: () => apiGet(`/documents/participant/${participantId}`),
    enabled: !!participantId,
  });
  const { data: issues } = useQuery({
    queryKey: ["issues", participantId],
    queryFn: () => apiGet(`/issues?participant_id=${participantId}`),
    enabled: !!participantId,
  });

  const integration = (integrations ?? []).find((r: any) => r.participant_id === participantId);
  const filteredSubmissions = (submissions ?? []).filter(
    (s: any) => submissionResultFilter === "All" || s.result === submissionResultFilter,
  );
  const {
    page: subPage,
    setPage: setSubPage,
    totalPages: subTotalPages,
    pageItems: subPageItems,
    total: subTotal,
    pageSize: subPageSize,
    start: subStart,
  } = usePagination(filteredSubmissions, 10);

  if (!participant) {
    return (
      <AppShell crumb="Participant">
        <div className="p-14 text-ink-muted">Loading…</div>
      </AppShell>
    );
  }

  return (
    <AppShell crumb={participant.name}>
      <header className="px-14 pb-5 pt-9">
        {!isParticipantAccount && (
          <button
            onClick={() => navigate({ to: "/participants" })}
            className="mb-3.5 flex items-center gap-1.5 text-ink-muted hover:text-black"
          >
            ← All participants
          </button>
        )}
        <div className="flex items-start justify-between gap-6">
          <div>
            <div className="flex items-center gap-3">
              <h1 className="text-[36px]">{participant.name}</h1>
              {integration && <StatusBadge value={integration.status} />}
            </div>
            <p className="mt-1.5 text-[15px] text-ink-muted">
              {participant.code} · {participant.type} ·{" "}
              {participant.is_active ? "Active" : "Inactive"}
            </p>
          </div>
          <div className="flex gap-2">
            {!isParticipantAccount && (
              <>
                <SecondaryButton onClick={() => setStatusDialog(true)}>Set status</SecondaryButton>
                <SecondaryButton onClick={() => setIssueDialog(true)}>New issue</SecondaryButton>
              </>
            )}
            {isParticipantAccount && (
              <PrimaryButton
                onClick={() =>
                  navigate({ to: "/upload", search: { participant: String(participantId) } as any })
                }
              >
                Upload file
              </PrimaryButton>
            )}
          </div>
        </div>
        <div className="mt-5 flex gap-1">
          {TABS.map((t) => (
            <button
              key={t}
              onClick={() => setTab(t)}
              className={`h-8 rounded px-3 text-[15px] ${tab === t ? "bg-[#EBEBEB] font-medium" : "text-ink-muted hover:bg-hover"}`}
            >
              {t}
            </button>
          ))}
        </div>
      </header>
      <hr className="border-border" />

      {tab === "Overview" && (
        <div className="grid grid-cols-2 gap-6 px-14 py-8">
          <div className="rounded-lg border border-border bg-white p-6">
            <h3 className="font-semibold">Integration</h3>
            <p className="mb-4 mt-0.5 text-[15px] text-ink-muted">
              Set manually or by schedule check. Not derived from the participant record.
            </p>
            <dl className="grid grid-cols-[160px_1fr] gap-y-3 gap-x-4 text-[15px]">
              <dt className="text-ink-muted">Status</dt>
              <dd>{integration ? <StatusBadge value={integration.status} /> : "—"}</dd>
              <dt className="text-ink-muted">Last updated</dt>
              <dd>{integration ? new Date(integration.updated_at).toLocaleString() : "—"}</dd>
              <dt className="text-ink-muted">Note</dt>
              <dd>{integration?.note || "—"}</dd>
              <dt className="text-ink-muted">Expected cadence</dt>
              <dd>Every {participant.expected_frequency_days} days</dd>
            </dl>
          </div>
          <div className="rounded-lg border border-border bg-white p-6">
            <h3 className="font-semibold">Snapshot</h3>
            <p className="mb-4 mt-0.5 text-[15px] text-ink-muted">Current period</p>
            <dl className="grid grid-cols-[160px_1fr] gap-y-3 gap-x-4 text-[15px]">
              <dt className="text-ink-muted">Submissions</dt>
              <dd>{submissions?.length ?? 0} on file</dd>
              <dt className="text-ink-muted">Documents</dt>
              <dd>{docs?.filter((d: any) => d.status !== "On File").length ?? 0} to chase</dd>
              <dt className="text-ink-muted">Open issues</dt>
              <dd>
                {issues?.filter((i: any) => i.status === "Open" || i.status === "In Progress")
                  .length ?? 0}
              </dd>
            </dl>
          </div>
        </div>
      )}

      {tab === "Submissions" && (
        <>
          <div className="flex flex-wrap items-center gap-2 border-t border-border px-14 py-3.5">
            {["All", "Passed", "Failed"].map((f) => (
              <button
                key={f}
                onClick={() => setSubmissionResultFilter(f)}
                className={`h-[30px] rounded-full px-3 text-[15px] ${
                  submissionResultFilter === f
                    ? "bg-brand text-white"
                    : "border border-border bg-white hover:bg-hover-strong"
                }`}
              >
                {f}
              </button>
            ))}
          </div>
          <TableShell>
          <table className="w-full border-t border-border">
            <thead>
              <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-14 py-2.5 text-left font-medium">Report</th>
                <th className="px-3 py-2.5 text-left font-medium">Submitted</th>
                <th className="px-3 py-2.5 text-left font-medium">Uploaded by</th>
                <th className="px-3 py-2.5 text-left font-medium">Result</th>
                <th className="px-14 py-2.5 text-right font-medium">Errors</th>
              </tr>
            </thead>
            <tbody>
              {subPageItems.map((s: any) => (
                <tr key={s.id} className="border-b border-border-soft hover:bg-hover">
                  <td className="px-14 py-3.5">
                    <button
                      onClick={() => downloadSubmission(s.id, s.filename)}
                      className="font-medium text-brand hover:underline"
                    >
                      {s.period}
                    </button>
                  </td>
                  <td className="px-3 py-3.5 text-ink-muted">
                    {new Date(s.uploaded_at).toLocaleString()}
                  </td>
                  <td className="px-3 py-3.5 text-ink-muted">{s.uploaded_by}</td>
                  <td className="px-3 py-3.5">
                    <StatusBadge value={s.result} />
                  </td>
                  <td className="px-14 py-3.5 text-right font-mono text-xs text-ink-muted">
                    {s.error_count}
                  </td>
                </tr>
              ))}
              {subTotal === 0 && (
                <tr>
                  <td colSpan={5} className="px-14 py-6 text-ink-muted">
                    Nothing submitted yet.
                  </td>
                </tr>
              )}
            </tbody>
          </table>
          <Pagination
            page={subPage}
            totalPages={subTotalPages}
            total={subTotal}
            pageSize={subPageSize}
            start={subStart}
            onPrev={() => setSubPage((p) => p - 1)}
            onNext={() => setSubPage((p) => p + 1)}
          />
          </TableShell>
        </>
      )}

      {tab === "Documents" && (
        <div>
          <div className="flex items-center justify-between px-14 pb-3.5 pt-6">
            <p className="text-[15px] text-ink-muted">
              Status is derived from the expiry date. Only{" "}
              <strong className="font-medium text-black">Missing</strong> is set by hand.
            </p>
            {isParticipantAccount && (
              <PrimaryButton onClick={() => setDocDialog(true)}>Upload document</PrimaryButton>
            )}
          </div>
          <table className="w-full border-t border-border">
            <thead>
              <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-14 py-2.5 text-left font-medium">Document type</th>
                <th className="px-3 py-2.5 text-left font-medium">File</th>
                <th className="px-3 py-2.5 text-left font-medium">Expires</th>
                <th className="px-14 py-2.5 text-right font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {(docs ?? []).map((row: any) => (
                <tr key={row.doc_type.id} className="border-b border-border-soft hover:bg-hover">
                  <td className="px-14 py-3.5 font-medium">{row.doc_type.name}</td>
                  <td className="px-3 py-3.5 font-mono text-xs">
                    {row.document ? (
                      <button
                        onClick={() => downloadDocument(row.document.id, row.document.filename)}
                        className="text-brand hover:underline"
                      >
                        {row.document.filename}
                      </button>
                    ) : (
                      <span className="text-ink-muted">—</span>
                    )}
                  </td>
                  <td className="px-3 py-3.5 text-ink-muted">
                    {row.document ? row.document.expiry_date ?? "No expiry" : "—"}
                  </td>
                  <td className="px-14 py-3.5 text-right">
                    <StatusBadge value={row.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {tab === "Issues" && (
        <div>
          <div className="flex items-center justify-between px-14 pb-3.5 pt-6">
            <p className="text-[15px] text-ink-muted">Issues raised against this participant.</p>
            {!isParticipantAccount && (
              <PrimaryButton onClick={() => setIssueDialog(true)}>New issue</PrimaryButton>
            )}
          </div>
          <table className="w-full border-t border-border">
            <thead>
              <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
                <th className="px-14 py-2.5 text-left font-medium">Issue</th>
                <th className="px-3 py-2.5 text-left font-medium">Severity</th>
                <th className="px-3 py-2.5 text-left font-medium">Assignee</th>
                <th className="px-3 py-2.5 text-left font-medium">Due</th>
                <th className="px-14 py-2.5 text-right font-medium">Status</th>
              </tr>
            </thead>
            <tbody>
              {(issues ?? []).map((i: any) => (
                <tr key={i.id} className="border-b border-border-soft hover:bg-hover">
                  <td className="px-14 py-3.5">{i.description}</td>
                  <td className="px-3 py-3.5">
                    <StatusBadge value={i.severity} />
                  </td>
                  <td className="px-3 py-3.5 text-ink-muted">{i.assignee || "Unassigned"}</td>
                  <td className="px-3 py-3.5 text-ink-muted">{i.due_date ?? "—"}</td>
                  <td className="px-14 py-3.5 text-right">
                    <StatusBadge value={i.status} />
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}

      {statusDialog && integration && (
        <SetStatusDialog
          integrationId={integration.id}
          currentStatus={integration.status}
          onClose={() => setStatusDialog(false)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["integrations"] })}
        />
      )}
      {issueDialog && (
        <NewIssueDialog
          participantId={participantId}
          onClose={() => setIssueDialog(false)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["issues", participantId] })}
        />
      )}
      {docDialog && (
        <UploadDocumentDialog
          participantId={participantId}
          onClose={() => setDocDialog(false)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["documents", participantId] })}
        />
      )}
    </AppShell>
  );
}

const STATUS_OPTIONS = ["Connected", "Degraded", "Disconnected", "Maintenance"];

function SetStatusDialog({
  integrationId,
  currentStatus,
  onClose,
  onSaved,
}: {
  integrationId: number;
  currentStatus: string;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [status, setStatus] = useState(currentStatus);
  const [note, setNote] = useState("");
  const mutation = useMutation({
    mutationFn: () => apiPatch(`/integrations/${integrationId}/status`, { status, note }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title="Set integration status" onClose={onClose}>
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

const SEVERITIES = ["Critical", "High", "Medium", "Low"];

function NewIssueDialog({
  participantId,
  onClose,
  onSaved,
}: {
  participantId: number;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [description, setDescription] = useState("");
  const [severity, setSeverity] = useState("Medium");
  const [assignee, setAssignee] = useState("");
  const [due, setDue] = useState("");
  const mutation = useMutation({
    mutationFn: () =>
      apiPost("/issues", {
        participant_id: participantId,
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

function UploadDocumentDialog({
  participantId,
  onClose,
  onSaved,
}: {
  participantId: number;
  onClose: () => void;
  onSaved: () => void;
}) {
  const { data: docTypes } = useQuery({
    queryKey: ["document-types"],
    queryFn: () => apiGet("/documents/types"),
  });
  const [docTypeId, setDocTypeId] = useState("");
  const [expiry, setExpiry] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const mutation = useMutation({
    mutationFn: () => {
      const form = new FormData();
      form.append("participant_id", String(participantId));
      form.append("doc_type_id", docTypeId);
      if (expiry) form.append("expiry_date", expiry);
      form.append("file", file!);
      return apiUpload("/documents/upload", form);
    },
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title="Upload document" onClose={onClose}>
      <Field label="Document type">
        <select
          className={inputClass}
          value={docTypeId}
          onChange={(e) => setDocTypeId(e.target.value)}
        >
          <option value="">Select a type</option>
          {(docTypes ?? []).map((t: any) => (
            <option key={t.id} value={t.id}>
              {t.name}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Expiry date (leave blank if none)">
        <input
          type="date"
          className={inputClass}
          value={expiry}
          onChange={(e) => setExpiry(e.target.value)}
        />
      </Field>
      <Field label="File">
        <input type="file" onChange={(e) => setFile(e.target.files?.[0] ?? null)} />
      </Field>
      <PrimaryButton
        className="w-full justify-center"
        onClick={() => mutation.mutate()}
        disabled={!docTypeId || !file || mutation.isPending}
      >
        Upload
      </PrimaryButton>
    </Modal>
  );
}
