import { useState } from "react";
import { createFileRoute, Link } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader, SecondaryButton } from "@/components/AppShell";
import { KpiCard } from "@/components/KpiCard";
import { ExportDialog } from "@/components/ExportDialog";
import { LineChart } from "@/components/LineChart";
import { useRole } from "@/context/RoleContext";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/")({
  component: OverviewRoute,
});

const SEVERITIES = ["Critical", "High", "Medium", "Low"];

function compactNumber(n: number): string {
  if (n >= 1_000_000) return `${(n / 1_000_000).toFixed(1)}M`;
  if (n >= 1_000) return `${(n / 1_000).toFixed(1)}K`;
  return String(Math.round(n));
}

function monthLabel(key: string): string {
  const [year, month] = key.split("-");
  return new Date(Number(year), Number(month) - 1).toLocaleDateString("en-US", { month: "short" });
}

function OverviewRoute() {
  const [exporting, setExporting] = useState(false);
  const { role } = useRole();
  const isBoard = role === "board";
  const { data: overview } = useQuery({
    queryKey: ["reports", "overview"],
    queryFn: () => apiGet("/reports/overview"),
  });
  const { data: trends } = useQuery({
    queryKey: ["reports", "trends"],
    queryFn: () => apiGet("/reports/trends"),
    enabled: isBoard,
  });
  const { data: integrations } = useQuery({
    queryKey: ["integrations"],
    queryFn: () => apiGet("/integrations"),
  });
  const { data: docsRoster } = useQuery({
    queryKey: ["documents", "roster"],
    queryFn: () => apiGet("/documents/roster"),
  });

  const attention = [
    ...(integrations ?? [])
      .filter((r: any) => r.status === "Degraded" || r.status === "Disconnected")
      .map((r: any) => ({
        participant: r.participant_name,
        kind: "Integration",
        detail: r.status,
        id: `int-${r.id}`,
      })),
    ...(docsRoster ?? [])
      .filter((d: any) => d.status === "Expired" || d.status === "Missing")
      .map((d: any) => ({
        participant: d.participant_name,
        kind: "Document",
        detail: `${d.doc_type} — ${d.status}`,
        id: `doc-${d.participant_id}-${d.doc_type}`,
      })),
  ].slice(0, 10);

  return (
    <AppShell crumb="Network overview">
      <PageHeader
        title="Network overview"
        description="State of the participant network."
        actions={
          <SecondaryButton onClick={() => setExporting(true)}>Export report</SecondaryButton>
        }
      />
      <hr className="border-border" />

      <div className="grid grid-cols-3 border-b border-border">
        <KpiCard label="Participants" value={overview?.participants_total ?? "—"} />
        <KpiCard
          label="Connected"
          value={overview?.participants_connected ?? "—"}
          of={overview ? `of ${overview.participants_total}` : undefined}
        />
        <KpiCard
          label="Degraded or worse"
          value={overview?.participants_degraded_or_worse ?? "—"}
        />
        <KpiCard
          label="Docs needing attention"
          value={overview?.documents_needing_attention ?? "—"}
        />
        <KpiCard label="Open issues" value={overview?.open_issues_total ?? "—"} />
        <KpiCard
          label="Critical issues"
          value={overview?.open_issues_by_severity?.Critical ?? "—"}
        />
      </div>

      {isBoard ? (
        <section>
          <div className="px-8 pb-3.5 pt-6">
            <h2 className="text-lg font-semibold">Network trends</h2>
            <p className="mt-0.5 text-[15px] text-ink-muted">Last {trends?.length ?? 6} months.</p>
          </div>
          <div className="grid grid-cols-4 gap-6 border-t border-border px-8 py-6">
            <TrendCard
              label="Transaction volume"
              data={trends?.map((m: any) => ({ label: monthLabel(m.month), value: m.volume }))}
              format={compactNumber}
            />
            <TrendCard
              label="On-time submission rate"
              data={trends?.map((m: any) => ({
                label: monthLabel(m.month),
                value: m.on_time_rate === null ? null : m.on_time_rate * 100,
              }))}
              format={(v) => `${Math.round(v)}%`}
            />
            <TrendCard
              label="Participants on network"
              data={trends?.map((m: any) => ({ label: monthLabel(m.month), value: m.cumulative_participants }))}
              format={compactNumber}
            />
            <TrendCard
              label="Issues raised"
              data={trends?.map((m: any) => ({ label: monthLabel(m.month), value: m.issues_raised }))}
              format={compactNumber}
            />
          </div>
        </section>
      ) : (
        <div className="grid grid-cols-[1.35fr_1fr]">
          <section className="border-r border-border">
            <div className="flex items-center justify-between px-8 pb-3.5 pt-6">
              <h2 className="text-lg font-semibold">Needs attention</h2>
              <span className="text-[15px] text-ink-muted">{attention.length} items</span>
            </div>
            <table className="w-full border-t border-border">
              <thead>
                <tr className="border-b border-border text-[12px] uppercase tracking-wide text-ink-muted">
                  <th className="px-8 py-2 text-left font-medium">Participant</th>
                  <th className="px-3 py-2 text-left font-medium">Item</th>
                  <th className="px-3 py-2 text-left font-medium">Detail</th>
                </tr>
              </thead>
              <tbody>
                {attention.map((a) => (
                  <tr key={a.id} className="border-b border-border-soft hover:bg-hover">
                    <td className="px-8 py-3 font-medium">{a.participant}</td>
                    <td className="px-3 py-3 text-ink-muted">{a.kind}</td>
                    <td className="px-3 py-3 text-ink-muted">{a.detail}</td>
                  </tr>
                ))}
                {attention.length === 0 && (
                  <tr>
                    <td colSpan={3} className="px-8 py-6 text-ink-muted">
                      Nothing needs attention right now.
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </section>

          <section>
            <div className="px-8 pb-3.5 pt-6">
              <h2 className="text-lg font-semibold">Open issues by severity</h2>
            </div>
            <div className="border-t border-border">
              {SEVERITIES.map((sv) => (
                <Link
                  key={sv}
                  to="/issues"
                  search={{ severity: sv } as any}
                  className="flex items-center justify-between border-b border-border-soft px-8 py-3.5 hover:bg-hover"
                >
                  <span>{sv}</span>
                  <span className="font-mono">{overview?.open_issues_by_severity?.[sv] ?? 0}</span>
                </Link>
              ))}
            </div>
          </section>
        </div>
      )}

      {exporting && <ExportDialog onClose={() => setExporting(false)} />}
    </AppShell>
  );
}

function TrendCard({
  label,
  data,
  format,
}: {
  label: string;
  data?: { label: string; value: number | null }[];
  format: (v: number) => string;
}) {
  return (
    <div className="rounded-lg border border-border bg-white p-4">
      <div className="text-[11px] uppercase tracking-wide text-ink-muted">{label}</div>
      <div className="mt-3">
        {data ? <LineChart data={data} format={format} /> : <div className="h-[100px]" />}
      </div>
    </div>
  );
}
