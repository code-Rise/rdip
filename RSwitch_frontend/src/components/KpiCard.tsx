export function KpiCard({
  label,
  value,
  of,
  note,
}: {
  label: string;
  value: React.ReactNode;
  of?: string;
  note?: string;
}) {
  return (
    <div className="border-r border-border bg-white p-6 last:border-r-0">
      <div className="text-[11px] uppercase tracking-wide text-ink-muted">{label}</div>
      <div className="mt-2.5 flex items-baseline gap-2">
        <span className="font-display text-4xl leading-none">{value}</span>
        {of && <span className="text-[13px] text-ink-muted">{of}</span>}
      </div>
      {note && <div className="mt-2 text-[13px] text-ink-muted">{note}</div>}
    </div>
  );
}
