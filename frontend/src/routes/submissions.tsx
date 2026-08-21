import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import { AppShell, PageHeader } from "@/components/AppShell";
import { StatusBadge } from "@/components/StatusBadge";
import { apiGet } from "@/lib/api";

export const Route = createFileRoute("/submissions")({
  component: SubmissionsRoute,
});

function SubmissionsRoute() {
  const navigate = useNavigate();
  const { data: roster } = useQuery({
    queryKey: ["submissions", "roster"],
    queryFn: () => apiGet("/submissions/roster"),
  });

  const reported = (roster ?? []).filter((r: any) => r.submission_count > 0);
  const neverReported = (roster ?? []).filter((r: any) => r.submission_count === 0);

  return (
    <AppShell crumb="Submissions">
      <PageHeader
        title="Submissions"
        description="Every participant that has reported, and their most recent submission."
      />
      <hr className="border-border" />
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
          {reported.map((r: any) => (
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
        </tbody>
      </table>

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
