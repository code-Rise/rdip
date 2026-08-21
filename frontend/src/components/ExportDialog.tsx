import { useState } from "react";
import { useQuery } from "@tanstack/react-query";
import { Modal, Field, inputClass } from "@/components/Modal";
import { PrimaryButton } from "@/components/AppShell";
import { apiGet, downloadReport } from "@/lib/api";

const REPORTS = [
  { value: "submission_history", label: "Submission history" },
  { value: "integration_status", label: "Integration status" },
  { value: "compliance_status", label: "Compliance status" },
  { value: "issues", label: "Open issues" },
];

export function ExportDialog({
  onClose,
  defaultReport,
}: {
  onClose: () => void;
  defaultReport?: string;
}) {
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
  });
  const [report, setReport] = useState(defaultReport ?? REPORTS[0].value);
  const [participantId, setParticipantId] = useState("");
  const [from, setFrom] = useState("");
  const [to, setTo] = useState("");
  const [format, setFormat] = useState<"xlsx" | "pdf">("xlsx");
  const [busy, setBusy] = useState(false);

  const run = async () => {
    setBusy(true);
    try {
      const params: Record<string, string> = { report, format };
      if (participantId) params.participant_id = participantId;
      if (from) params.date_from = from;
      if (to) params.date_to = to;
      await downloadReport(params, `${report}.${format}`);
      onClose();
    } finally {
      setBusy(false);
    }
  };

  return (
    <Modal title="Export report" onClose={onClose}>
      <Field label="Report">
        <select className={inputClass} value={report} onChange={(e) => setReport(e.target.value)}>
          {REPORTS.map((r) => (
            <option key={r.value} value={r.value}>
              {r.label}
            </option>
          ))}
        </select>
      </Field>
      <Field label="Participant">
        <select
          className={inputClass}
          value={participantId}
          onChange={(e) => setParticipantId(e.target.value)}
        >
          <option value="">All participants</option>
          {(participants ?? []).map((p: any) => (
            <option key={p.id} value={p.id}>
              {p.name}
            </option>
          ))}
        </select>
      </Field>
      <div className="mb-4 flex gap-3">
        <Field label="From">
          <input
            type="date"
            className={inputClass}
            value={from}
            onChange={(e) => setFrom(e.target.value)}
          />
        </Field>
        <Field label="To">
          <input
            type="date"
            className={inputClass}
            value={to}
            onChange={(e) => setTo(e.target.value)}
          />
        </Field>
      </div>
      <Field label="Format">
        <select
          className={inputClass}
          value={format}
          onChange={(e) => setFormat(e.target.value as "xlsx" | "pdf")}
        >
          <option value="xlsx">Excel (.xlsx)</option>
          <option value="pdf">PDF</option>
        </select>
      </Field>
      <PrimaryButton className="w-full justify-center" onClick={run} disabled={busy}>
        {busy ? "Preparing…" : "Export"}
      </PrimaryButton>
    </Modal>
  );
}
