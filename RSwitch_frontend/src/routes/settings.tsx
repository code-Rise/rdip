import { useState } from "react";
import { createFileRoute } from "@tanstack/react-router";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { PageHeader, PrimaryButton, SecondaryButton, AppShell } from "@/components/AppShell";
import { Modal, Field, inputClass } from "@/components/Modal";
import { apiGet, apiPost } from "@/lib/api";

export const Route = createFileRoute("/settings")({
  component: SettingsRoute,
});

const TABS = ["Templates", "Document types"] as const;

function SettingsRoute() {
  const [tab, setTab] = useState<(typeof TABS)[number]>("Templates");

  return (
    <AppShell crumb="Configuration">
      <PageHeader
        title="Configuration"
        description="Templates and required document types are data, not code. Admins change them here."
      />
      <div className="flex gap-1 px-14 pb-5">
        {TABS.map((t) => (
          <button
            key={t}
            onClick={() => setTab(t)}
            className={`h-8 rounded px-3 text-[13px] ${tab === t ? "bg-[#EBEBEB] font-medium" : "text-ink-muted hover:bg-hover"}`}
          >
            {t}
          </button>
        ))}
      </div>
      <hr className="border-border" />
      {tab === "Templates" ? <TemplatesPanel /> : <DocTypesPanel />}
    </AppShell>
  );
}

function TemplatesPanel() {
  const queryClient = useQueryClient();
  const { data: templates } = useQuery({
    queryKey: ["templates"],
    queryFn: () => apiGet("/templates"),
  });
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });
  const [activeId, setActiveId] = useState<number | null>(null);
  const [creating, setCreating] = useState(false);
  const [addingColumn, setAddingColumn] = useState(false);
  const byId = new Map<number, any>((participants ?? []).map((p: any) => [p.id, p]));

  const active = (templates ?? []).find((t: any) => t.id === (activeId ?? templates?.[0]?.id));
  const { data: columns } = useQuery({
    queryKey: ["template-columns", active?.id],
    queryFn: () => apiGet(`/templates/${active.id}/columns`),
    enabled: !!active,
  });

  const publish = useMutation({
    mutationFn: () => apiPost(`/templates/${active.id}/publish`, {}),
    onSuccess: () => queryClient.invalidateQueries({ queryKey: ["templates"] }),
  });

  return (
    <div className="grid grid-cols-[260px_1fr] gap-8 px-14 py-8">
      <div className="overflow-hidden rounded-lg border border-border bg-white">
        <div className="flex items-center justify-between border-b border-border px-4 py-3 text-[10px] uppercase tracking-wide text-ink-muted">
          FSP templates
          <button onClick={() => setCreating(true)} className="text-black underline">
            New
          </button>
        </div>
        {(templates ?? []).map((t: any) => (
          <button
            key={t.id}
            onClick={() => setActiveId(t.id)}
            className={`flex w-full flex-col items-start gap-0.5 border-b border-border-soft px-4 py-3 text-left ${
              active?.id === t.id ? "bg-hover-strong" : "bg-white hover:bg-hover"
            }`}
          >
            <span className="font-medium">{t.name}</span>
            <span className="text-[11px] text-ink-muted">
              v{t.version} · {byId.get(t.participant_id)?.name ?? t.participant_id}
            </span>
          </button>
        ))}
      </div>

      {active ? (
        <div className="overflow-hidden rounded-lg border border-border bg-white">
          <div className="flex items-start justify-between gap-4 border-b border-border px-6 py-5">
            <div>
              <h3 className="text-[15px] font-semibold">{active.name}</h3>
              <p className="text-[13px] text-ink-muted">
                v{active.version} · applies to {byId.get(active.participant_id)?.name}
              </p>
            </div>
            <div className="flex gap-2">
              <SecondaryButton className="h-8 px-3" onClick={() => setAddingColumn(true)}>
                Add column
              </SecondaryButton>
              <PrimaryButton
                className="h-8 px-3"
                onClick={() => publish.mutate()}
                disabled={publish.isPending}
              >
                Publish version
              </PrimaryButton>
            </div>
          </div>
          <table className="w-full">
            <thead>
              <tr className="border-b border-border text-[10px] uppercase tracking-wide text-ink-muted">
                <th className="px-6 py-2 text-left font-medium">Column</th>
                <th className="px-3 py-2 text-left font-medium">Type</th>
                <th className="px-3 py-2 text-left font-medium">Rule</th>
                <th className="px-6 py-2 text-right font-medium">Required</th>
              </tr>
            </thead>
            <tbody>
              {(columns ?? []).map((c: any) => (
                <tr key={c.id} className="border-b border-border-soft">
                  <td className="px-6 py-2.5 font-mono text-xs">{c.name}</td>
                  <td className="px-3 py-2.5 text-ink-muted">{c.type}</td>
                  <td className="px-3 py-2.5 text-ink-muted">{c.rule || "—"}</td>
                  <td className="px-6 py-2.5 text-right">{c.required ? "Required" : "Optional"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      ) : (
        <div className="p-6 text-ink-muted">No template selected yet.</div>
      )}

      {creating && (
        <NewTemplateDialog
          participants={participants ?? []}
          onClose={() => setCreating(false)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["templates"] })}
        />
      )}
      {addingColumn && active && (
        <AddColumnDialog
          templateId={active.id}
          onClose={() => setAddingColumn(false)}
          onSaved={() =>
            queryClient.invalidateQueries({ queryKey: ["template-columns", active.id] })
          }
        />
      )}
    </div>
  );
}

function NewTemplateDialog({
  participants,
  onClose,
  onSaved,
}: {
  participants: any[];
  onClose: () => void;
  onSaved: () => void;
}) {
  const [participantId, setParticipantId] = useState(participants[0]?.id ?? "");
  const [name, setName] = useState("");
  const mutation = useMutation({
    mutationFn: () =>
      apiPost("/templates", {
        participant_id: Number(participantId),
        name,
        version: 1,
        applies_to: "",
      }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title="New template" onClose={onClose}>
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
      <Field label="Template name">
        <input
          className={inputClass}
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Monthly transaction report"
        />
      </Field>
      <PrimaryButton
        className="w-full justify-center"
        onClick={() => mutation.mutate()}
        disabled={!name.trim() || mutation.isPending}
      >
        Create
      </PrimaryButton>
    </Modal>
  );
}

const COLUMN_TYPES = ["string", "number", "date", "enum"];

function AddColumnDialog({
  templateId,
  onClose,
  onSaved,
}: {
  templateId: number;
  onClose: () => void;
  onSaved: () => void;
}) {
  const [name, setName] = useState("");
  const [type, setType] = useState("string");
  const [rule, setRule] = useState("");
  const [required, setRequired] = useState(true);
  const mutation = useMutation({
    mutationFn: () =>
      apiPost(`/templates/${templateId}/columns`, { name, type, rule, required, position: 0 }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title="Add column" onClose={onClose}>
      <Field label="Column name">
        <input className={inputClass} value={name} onChange={(e) => setName(e.target.value)} />
      </Field>
      <Field label="Type">
        <select className={inputClass} value={type} onChange={(e) => setType(e.target.value)}>
          {COLUMN_TYPES.map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </Field>
      <Field label="Rule (optional, e.g. regex:^[0-9]+$)">
        <input className={inputClass} value={rule} onChange={(e) => setRule(e.target.value)} />
      </Field>
      <label className="mb-4 flex items-center gap-2 text-[13px]">
        <input type="checkbox" checked={required} onChange={(e) => setRequired(e.target.checked)} />
        Required
      </label>
      <PrimaryButton
        className="w-full justify-center"
        onClick={() => mutation.mutate()}
        disabled={!name.trim() || mutation.isPending}
      >
        Add column
      </PrimaryButton>
    </Modal>
  );
}

function DocTypesPanel() {
  const queryClient = useQueryClient();
  const { data: docTypes } = useQuery({
    queryKey: ["document-types"],
    queryFn: () => apiGet("/documents/types"),
  });
  const [adding, setAdding] = useState(false);

  return (
    <div className="max-w-[900px] px-14 py-8">
      <div className="overflow-hidden rounded-lg border border-border bg-white">
        <div className="flex items-start justify-between gap-4 border-b border-border px-6 py-5">
          <div>
            <h3 className="text-[15px] font-semibold">Required document types</h3>
            <p className="text-[13px] text-ink-muted">
              A required type with no upload shows as Missing on the participant.
            </p>
          </div>
          <SecondaryButton className="h-8 px-3" onClick={() => setAdding(true)}>
            Add type
          </SecondaryButton>
        </div>
        <table className="w-full">
          <thead>
            <tr className="border-b border-border text-[10px] uppercase tracking-wide text-ink-muted">
              <th className="px-6 py-2 text-left font-medium">Type</th>
              <th className="px-6 py-2 text-left font-medium">Renewal</th>
            </tr>
          </thead>
          <tbody>
            {(docTypes ?? []).map((t: any) => (
              <tr key={t.id} className="border-b border-border-soft">
                <td className="px-6 py-2.5">{t.name}</td>
                <td className="px-6 py-2.5 text-ink-muted">
                  {t.renewal_months ? `Every ${t.renewal_months} months` : "No expiry"}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      {adding && (
        <AddDocTypeDialog
          onClose={() => setAdding(false)}
          onSaved={() => queryClient.invalidateQueries({ queryKey: ["document-types"] })}
        />
      )}
    </div>
  );
}

function AddDocTypeDialog({ onClose, onSaved }: { onClose: () => void; onSaved: () => void }) {
  const [name, setName] = useState("");
  const [renewalMonths, setRenewalMonths] = useState("");
  const mutation = useMutation({
    mutationFn: () =>
      apiPost("/documents/types", {
        name,
        renewal_months: renewalMonths ? Number(renewalMonths) : null,
      }),
    onSuccess: () => {
      onSaved();
      onClose();
    },
  });

  return (
    <Modal title="Add document type" onClose={onClose}>
      <Field label="Name">
        <input
          className={inputClass}
          value={name}
          onChange={(e) => setName(e.target.value)}
          placeholder="e.g. Operating licence"
        />
      </Field>
      <Field label="Renewal period, in months (leave blank if it never expires)">
        <input
          className={inputClass}
          value={renewalMonths}
          onChange={(e) => setRenewalMonths(e.target.value)}
          type="number"
        />
      </Field>
      <PrimaryButton
        className="w-full justify-center"
        onClick={() => mutation.mutate()}
        disabled={!name.trim() || mutation.isPending}
      >
        Add type
      </PrimaryButton>
    </Modal>
  );
}
