/** A hand-rolled SVG line chart — no charting library. Kept deliberately
 * minimal (one or two series, no gridlines, no legends beyond a caption)
 * to match the flat design rather than pulling in a full chart stack. */

type Point = { label: string; value: number | null };

const WIDTH = 280;
const HEIGHT = 100;
const PAD = 8;

function buildPath(points: Point[], min: number, max: number): string {
  const range = max - min || 1;
  const step = (WIDTH - PAD * 2) / Math.max(points.length - 1, 1);
  const coords = points.map((p, i) => {
    const x = PAD + i * step;
    if (p.value === null) return null;
    const y = HEIGHT - PAD - ((p.value - min) / range) * (HEIGHT - PAD * 2);
    return [x, y] as const;
  });
  let path = "";
  coords.forEach((c) => {
    if (!c) return;
    path += path === "" ? `M ${c[0]} ${c[1]}` : ` L ${c[0]} ${c[1]}`;
  });
  return path;
}

export function LineChart({
  data,
  color = "#953138",
  format = (v: number) => String(v),
}: {
  data: Point[];
  color?: string;
  format?: (v: number) => string;
}) {
  const values = data.map((d) => d.value).filter((v): v is number => v !== null);
  const min = Math.min(0, ...values);
  const max = Math.max(1, ...values);
  const path = buildPath(data, min, max);
  const step = (WIDTH - PAD * 2) / Math.max(data.length - 1, 1);
  const last = data.at(-1);

  return (
    <div>
      <svg viewBox={`0 0 ${WIDTH} ${HEIGHT}`} className="w-full" style={{ height: HEIGHT }}>
        <line x1={PAD} y1={HEIGHT - PAD} x2={WIDTH - PAD} y2={HEIGHT - PAD} stroke="#E4E4E4" strokeWidth={1} />
        <path d={path} fill="none" stroke={color} strokeWidth={2} strokeLinecap="round" strokeLinejoin="round" />
        {data.map((p, i) =>
          p.value === null ? null : (
            <circle
              key={i}
              cx={PAD + i * step}
              cy={HEIGHT - PAD - ((p.value - min) / (max - min || 1)) * (HEIGHT - PAD * 2)}
              r={2.5}
              fill={color}
            />
          ),
        )}
      </svg>
      <div className="mt-1.5 flex justify-between text-[11px] text-ink-muted">
        <span>{data[0]?.label}</span>
        <span>{data.at(-1)?.label}</span>
      </div>
      {last?.value !== null && last?.value !== undefined && (
        <div className="mt-1 font-mono text-[13px] text-ink-muted">Latest: {format(last.value)}</div>
      )}
    </div>
  );
}
