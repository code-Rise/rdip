/** Always sits at the bottom of the table area, regardless of how many
 * rows the current page has — pair with <TableShell> below, which is
 * what actually reserves the height so a short last page doesn't pull
 * this up under the last row. */
export function Pagination({
  page,
  totalPages,
  total,
  pageSize,
  start,
  onPrev,
  onNext,
}: {
  page: number;
  totalPages: number;
  total: number;
  pageSize: number;
  start: number;
  onPrev: () => void;
  onNext: () => void;
}) {
  const end = Math.min(start + pageSize, total);
  return (
    <div className="mt-auto flex items-center justify-between border-t border-border px-14 py-3.5 text-[13px] text-ink-muted">
      <span>{total === 0 ? "No results" : `Showing ${start + 1}–${end} of ${total}`}</span>
      <div className="flex items-center gap-3">
        <button
          onClick={onPrev}
          disabled={page <= 1}
          className="h-8 rounded border border-border bg-white px-3 hover:bg-hover-strong disabled:opacity-40"
        >
          Prev
        </button>
        <span className="font-mono text-[12px]">
          {page} / {totalPages}
        </span>
        <button
          onClick={onNext}
          disabled={page >= totalPages}
          className="h-8 rounded border border-border bg-white px-3 hover:bg-hover-strong disabled:opacity-40"
        >
          Next
        </button>
      </div>
    </div>
  );
}

/** Reserves enough height for a full page of rows (roughly minRows worth,
 * plus a header row) so a short last page doesn't pull `<Pagination>` —
 * placed as the last child with mt-auto — up under the last row. Keeps
 * the pagination bar at a consistent position as you page through,
 * without ballooning to fill the viewport when other content follows
 * (e.g. a second table below). */
export function TableShell({
  children,
  minRows = 10,
}: {
  children: React.ReactNode;
  minRows?: number;
}) {
  return (
    <div className="flex flex-col" style={{ minHeight: 40 + minRows * 52 }}>
      {children}
    </div>
  );
}
