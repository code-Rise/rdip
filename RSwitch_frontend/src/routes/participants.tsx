import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/participants")({
  component: ParticipantsRoute,
});

function ParticipantsRoute() {
  const navigate = useNavigate();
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

  return (
    <AppShell crumb="Participants">
      <PageHeader
        title="Participants"
        description={`${participants?.length ?? 0} institutions reporting into RDIP.`}
      />
      <hr className="border-border" />
      <table className="w-full">
        <thead>
          <tr className="border-b border-border text-[10px] uppercase tracking-wide text-ink-muted">
            <th className="px-14 py-2.5 text-left font-medium">Participant</th>
            <th className="px-3 py-2.5 text-left font-medium">Code</th>
            <th className="px-3 py-2.5 text-left font-medium">Type</th>
            <th className="px-3 py-2.5 text-left font-medium">Integration</th>
            <th className="px-3 py-2.5 text-right font-medium">Docs to chase</th>
            <th className="px-14 py-2.5 text-right font-medium">Open issues</th>
          </tr>
        </thead>
        <tbody>
          {(participants ?? []).map((p: any) => {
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
        </tbody>
      </table>
    </AppShell>
  );
}
