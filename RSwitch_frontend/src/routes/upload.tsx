import { useEffect, useMemo, useState } from "react";
import { createFileRoute, useNavigate, useSearch } from "@tanstack/react-router";
import { useMutation, useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader, PrimaryButton, SecondaryButton } from "@/components/AppShell";
import { useAuth } from "@/context/AuthContext";
import { apiGet, apiUpload } from "@/lib/api";

export const Route = createFileRoute("/upload")({
  component: UploadRoute,
});

const CURRENT_MONTH = new Date().toISOString().slice(0, 7); // YYYY-MM

function UploadRoute() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const isParticipantAccount = user?.role === "participant";
  const search = useSearch({ strict: false }) as { participant?: string };
  const { data: participants } = useQuery({
    queryKey: ["participants"],
    queryFn: () => apiGet("/participants"),
    enabled: !isParticipantAccount,
  });
  const { data: myParticipant } = useQuery({
    queryKey: ["participants", "me"],
    queryFn: () => apiGet("/participants/me"),
    enabled: isParticipantAccount,
  });
  const [participantId, setParticipantId] = useState(
    isParticipantAccount ? String(user!.participantId) : search.participant ?? "",
  );
  const [period, setPeriod] = useState(CURRENT_MONTH);
  const [file, setFile] = useState<File | null>(null);
  const [result, setResult] = useState<any | null>(null);

  useEffect(() => {
    // Uploading is the participant's own action now — RSwitch staff no
    // longer submit data on anyone's behalf.
    if (user && !isParticipantAccount) navigate({ to: "/" });
  }, [user, isParticipantAccount]);

  const { data: templates } = useQuery({
    queryKey: ["templates"],
    queryFn: () => apiGet("/templates"),
  });
  const template = useMemo(
    () =>
      (templates ?? [])
        .filter((t: any) => String(t.participant_id) === participantId)
        .sort((a: any, b: any) => b.version - a.version)[0],
    [templates, participantId],
  );
  const { data: columns } = useQuery({
    queryKey: ["template-columns", template?.id],
    queryFn: () => apiGet(`/templates/${template.id}/columns`),
    enabled: !!template,
  });

  const mutation = useMutation({
    mutationFn: () => {
      const form = new FormData();
      form.append("participant_id", participantId);
      form.append("period", period);
      form.append("file", file!);
      return apiUpload("/submissions/upload", form);
    },
    onSuccess: (data) => setResult(data),
    onError: (error: Error) =>
      setResult({
        result: "Failed",
        error_count: 1,
        errors: [{ row: 0, field: "", error: error.message }],
      }),
  });

  return (
    <AppShell crumb="Submit transaction report">
      <PageHeader title="Submit transaction report" description="CSV or XLSX" />
      <hr className="border-border" />
      <div className="grid grid-cols-[1fr_300px] gap-8 px-14 py-8">
        <div className="flex flex-col gap-5">
          <div className="flex gap-3">
            {isParticipantAccount ? (
              <div className="h-9 w-64 rounded border border-border bg-white px-2 flex items-center font-medium">
                {myParticipant?.name ?? "…"}
              </div>
            ) : (
              <select
                className="h-9 w-64 rounded border border-[#EBEBEB] bg-white px-2"
                value={participantId}
                onChange={(e) => {
                  setParticipantId(e.target.value);
                  setResult(null);
                }}
              >
                <option value="">Select a participant</option>
                {(participants ?? []).map((p: any) => (
                  <option key={p.id} value={p.id}>
                    {p.name}
                  </option>
                ))}
              </select>
            )}
            <label className="flex items-center gap-2 text-[13px] text-ink-muted">
              Reporting period
              <input
                type="month"
                value={period}
                max={CURRENT_MONTH}
                onChange={(e) => {
                  setPeriod(e.target.value);
                  setResult(null);
                }}
                className="h-9 rounded border border-[#EBEBEB] bg-white px-2 text-black"
              />
            </label>
          </div>

          {!result && (
            <div className="rounded-lg border border-dashed border-[#C9C9C9] bg-white p-12 text-center">
              <h3 className="font-display text-2xl">Choose a file to validate</h3>
              <p className="mb-5 mt-1.5 text-[15px] text-ink-muted">
                Only .csv and .xlsx are accepted. Validation runs before anything is stored.
              </p>
              <input
                type="file"
                accept=".csv,.xlsx"
                onChange={(e) => setFile(e.target.files?.[0] ?? null)}
                className="mx-auto block"
              />
              <PrimaryButton
                className="mx-auto mt-5"
                disabled={!file || !participantId || !period || !template || mutation.isPending}
                onClick={() => mutation.mutate()}
              >
                {mutation.isPending ? "Validating…" : "Validate and submit"}
              </PrimaryButton>
              {participantId && !template && (
                <p className="mt-3 text-[15px] text-[#E5595E]">
                  No ingestion template configured for this participant yet.
                </p>
              )}
            </div>
          )}

          {result?.result === "Passed" && (
            <div className="rounded-lg border border-border bg-white p-6">
              <div className="font-medium">All rows passed. Nothing was rejected.</div>
              <p className="mt-1 text-[15px] text-ink-muted">
                The submission is recorded in this participant's history.
              </p>
              <SecondaryButton
                className="mt-4"
                onClick={() =>
                  navigate({ to: "/participant", search: { id: participantId } as any })
                }
              >
                View submission history
              </SecondaryButton>
            </div>
          )}

          {result?.result === "Failed" && (
            <div>
              <div className="rounded-lg border border-[#E5595E] bg-white p-5">
                <div className="font-medium text-[#E5595E]">
                  Validation failed. Nothing was ingested.
                </div>
                <p className="max-w-[62ch] text-[15px] text-ink-muted">
                  A file is accepted in full or rejected in full — no rows from this attempt were
                  written to the database.
                </p>
              </div>
              <div className="mt-5 overflow-hidden rounded-lg border border-border">
                <div className="flex items-center justify-between border-b border-border px-5 py-4">
                  <h3 className="text-[17px] font-semibold">Error report</h3>
                  <span className="text-[15px] text-ink-muted">
                    {result.error_count} violations
                  </span>
                </div>
                <table className="w-full">
                  <thead>
                    <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
                      <th className="w-16 px-5 py-2 text-left font-medium">Row</th>
                      <th className="px-3 py-2 text-left font-medium">Column</th>
                      <th className="px-5 py-2 text-left font-medium">Error</th>
                    </tr>
                  </thead>
                  <tbody>
                    {result.errors.map((err: any, i: number) => (
                      <tr key={i} className="border-b border-border-soft">
                        <td className="px-5 py-2.5 font-mono text-xs">{err.row}</td>
                        <td className="px-3 py-2.5 font-mono text-xs">{err.field}</td>
                        <td className="px-5 py-2.5 text-ink-muted">{err.error}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
              <SecondaryButton className="mt-4" onClick={() => setResult(null)}>
                Try again
              </SecondaryButton>
            </div>
          )}
        </div>

        {template && (
          <aside className="rounded-lg border border-border bg-white p-5">
            <h3 className="text-sm font-semibold">Expected template</h3>
            <p className="mb-4 mt-0.5 text-[15px] text-ink-muted">
              {template.name} · v{template.version}
            </p>
            <div className="flex flex-col border-t border-border-soft">
              {(columns ?? []).map((c: any) => (
                <div
                  key={c.id}
                  className="flex items-baseline justify-between gap-3 border-b border-border-soft py-2"
                >
                  <span className="font-mono text-xs">{c.name}</span>
                  <span className="text-[13px] text-ink-muted">
                    {c.type}
                    {c.required ? "" : " · optional"}
                  </span>
                </div>
              ))}
            </div>
            {!isParticipantAccount && (
              <SecondaryButton
                className="mt-4 w-full justify-center"
                onClick={() => navigate({ to: "/settings" })}
              >
                Edit template
              </SecondaryButton>
            )}
          </aside>
        )}
      </div>
    </AppShell>
  );
}
