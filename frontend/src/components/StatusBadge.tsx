import { cn } from "@/lib/utils";

type Variant = "solid" | "muted" | "bad";

const VARIANT_BY_VALUE: Record<string, Variant> = {
  // Integration status
  Connected: "solid",
  Degraded: "muted",
  Disconnected: "bad",
  Maintenance: "muted",
  // Submission result
  Passed: "solid",
  Failed: "bad",
  // Document status
  "On File": "solid",
  "Expiring Soon": "muted",
  Expired: "bad",
  Missing: "bad",
  // Issue status
  Open: "muted",
  "In Progress": "solid",
  Resolved: "muted",
  Closed: "muted",
  // Issue severity
  Critical: "bad",
  High: "bad",
  Medium: "muted",
  Low: "muted",
};

const VARIANT_CLASSES: Record<Variant, string> = {
  solid: "bg-black text-white",
  muted: "bg-[#F0F0F0] text-black",
  bad: "border border-[#E5595E] text-[#E5595E]",
};

export function StatusBadge({ value, className }: { value: string; className?: string }) {
  const variant = VARIANT_BY_VALUE[value] ?? "muted";
  return (
    <span
      className={cn(
        "inline-flex items-center rounded-full px-2.5 py-0.5 text-xs font-medium",
        VARIANT_CLASSES[variant],
        className,
      )}
    >
      {value}
    </span>
  );
}
