import React from "react";
import { Link, useLocation, useNavigate } from "@tanstack/react-router";
import { useQuery } from "@tanstack/react-query";
import {
  LayoutGrid,
  UploadCloud,
  Building2,
  Inbox,
  Waves,
  FileText,
  CircleAlert,
  SlidersHorizontal,
  Bell,
  Search,
} from "lucide-react";
import { useRole } from "@/context/RoleContext";
import { useAuth } from "@/context/AuthContext";
import { apiGet } from "@/lib/api";
import { ROLES, type Role, visible, type ModuleKey } from "@/lib/roles";
import { cn } from "@/lib/utils";

const PERIOD_LABEL = new Date().toLocaleDateString("en-US", { month: "long", year: "numeric" });

function useOverview(enabled: boolean) {
  return useQuery({
    queryKey: ["reports", "overview"],
    queryFn: () => apiGet("/reports/overview"),
    refetchInterval: 60_000,
    enabled,
  });
}

const NAV: {
  to: string;
  label: string;
  moduleKey: ModuleKey;
  icon: React.ElementType;
  count?: (o: any) => number;
}[] = [
  { to: "/", label: "Overview", moduleKey: "overview", icon: LayoutGrid },
  {
    to: "/participants",
    label: "Participants",
    moduleKey: "participants",
    icon: Building2,
    count: (o) => o?.participants_total,
  },
  { to: "/submissions", label: "Submissions", moduleKey: "submissions", icon: Inbox },
  {
    to: "/integrations",
    label: "Integrations",
    moduleKey: "integrations",
    icon: Waves,
    count: (o) => o?.participants_degraded_or_worse,
  },
  {
    to: "/compliance",
    label: "Documents",
    moduleKey: "compliance",
    icon: FileText,
    count: (o) => o?.documents_needing_attention,
  },
  {
    to: "/issues",
    label: "Issues",
    moduleKey: "issues",
    icon: CircleAlert,
    count: (o) => o?.open_issues_total,
  },
  { to: "/settings", label: "Configuration", moduleKey: "settings", icon: SlidersHorizontal },
  { to: "/participant", label: "My reporting", moduleKey: "myPortal", icon: UploadCloud },
];

export function AppShell({ crumb, children }: { crumb: string; children: React.ReactNode }) {
  const { role, setRole, roleLabel } = useRole();
  const { user, isAuthenticated, initialized } = useAuth();
  const navigate = useNavigate();
  const location = useLocation();
  const isParticipantAccount = user?.role === "participant";
  const effectiveRole = isParticipantAccount ? "participant" : role;
  const { data: overview } = useOverview(!isParticipantAccount);

  React.useEffect(() => {
    // Wait for the initial /auth/me check to settle — a stale or expired
    // token sits in localStorage until that resolves, so deciding whether
    // to redirect before then would either bounce a still-valid session
    // or (worse) never re-run once the check finishes and invalidates it.
    if (!initialized) return;
    if (!isAuthenticated) {
      navigate({ to: "/login" });
      return;
    }
    // A participant login shouldn't even be able to reach a staff-only
    // route by typing the URL — every list/detail endpoint is scoped
    // server-side too, but there's no reason to let them land on a screen
    // that will just 403. /upload is the exception: uploading is the
    // participant's own action now.
    const allowedForParticipant = location.pathname === "/participant" || location.pathname === "/upload";
    if (isParticipantAccount && !allowedForParticipant) {
      navigate({ to: "/participant" });
    }
  }, [initialized, isAuthenticated, isParticipantAccount, location.pathname]);

  const initials = (user?.fullName || "RD")
    .split(" ")
    .map((p) => p[0])
    .slice(0, 2)
    .join("")
    .toUpperCase();

  return (
    <div className="flex h-screen min-h-[700px] overflow-hidden bg-paper text-sm text-black">
      <aside className="flex w-64 flex-none flex-col border-r border-border">
        <div className="flex h-14 flex-none items-center gap-2.5 border-b border-border px-5">
          <div className="grid h-7 w-7 place-items-center rounded bg-brand text-[13px] font-bold text-white">
            R
          </div>
          <div className="flex flex-col">
            <span className="font-semibold">RDIP</span>
            <span className="text-[12px] uppercase tracking-wide text-ink-muted">RSwitch</span>
          </div>
        </div>
        <nav className="flex flex-1 flex-col gap-0.5 overflow-y-auto p-3">
          {NAV.filter((item) => visible(effectiveRole, item.moduleKey)).map((item) => (
            <NavButton key={item.to} {...item} count={item.count?.(overview)} />
          ))}
        </nav>
        <div className="flex flex-col gap-1 border-t border-border px-5 py-3.5">
          <span className="text-[12px] uppercase tracking-wide text-ink-muted">
            Reporting period
          </span>
          <span className="font-medium">{PERIOD_LABEL}</span>
        </div>
      </aside>

      <main className="flex min-w-0 flex-1 flex-col overflow-hidden">
        <div className="flex h-14 flex-none items-center justify-between gap-4 border-b border-border px-6">
          <div className="flex min-w-0 items-center gap-2 text-ink-muted">
            <Link to={isParticipantAccount ? "/participant" : "/"} className="hover:text-black">
              RDIP
            </Link>
            <span>/</span>
            <span className="truncate font-medium text-black">{crumb}</span>
          </div>
          <div className="flex items-center gap-2.5">
            {!isParticipantAccount && (
              <div className="flex h-8 w-52 items-center gap-2 rounded border border-border px-2.5 text-ink-muted">
                <Search size={14} />
                <span className="text-[15px]">Search participants</span>
              </div>
            )}
            {isParticipantAccount ? (
              <span className="rounded border border-border bg-white px-2.5 py-1.5 text-[13px] text-ink-muted">
                Participant
              </span>
            ) : (
              <>
                <select
                  value={roleLabel}
                  onChange={(e) => {
                    const found = ROLES.find((r) => r.label === e.target.value);
                    if (found) setRole(found.id as Role);
                  }}
                  className="h-8 rounded border border-border bg-white px-2 cursor-pointer"
                >
                  {ROLES.map((r) => (
                    <option key={r.id}>{r.label}</option>
                  ))}
                </select>
                <button
                  onClick={() => navigate({ to: "/issues", search: { mine: "1" } as any })}
                  className="relative grid h-8 w-8 place-items-center rounded border border-border bg-white"
                  aria-label="My issues"
                >
                  <Bell size={15} />
                </button>
              </>
            )}
            <UserMenu initials={initials} />
          </div>
        </div>
        <div className="flex-1 overflow-y-auto">{children}</div>
      </main>
    </div>
  );
}

function UserMenu({ initials }: { initials: string }) {
  const { user, logout } = useAuth();
  const navigate = useNavigate();
  const [open, setOpen] = React.useState(false);
  const ref = React.useRef<HTMLDivElement>(null);

  React.useEffect(() => {
    if (!open) return;
    const onClick = (e: MouseEvent) => {
      if (ref.current && !ref.current.contains(e.target as Node)) setOpen(false);
    };
    document.addEventListener("mousedown", onClick);
    return () => document.removeEventListener("mousedown", onClick);
  }, [open]);

  return (
    <div className="relative" ref={ref}>
      <button
        onClick={() => setOpen((o) => !o)}
        className="grid h-[30px] w-[30px] place-items-center rounded-full bg-brand-soft text-[13px] font-semibold text-brand"
        aria-label="Account menu"
      >
        {initials}
      </button>
      {open && (
        <div className="absolute right-0 top-[38px] z-40 w-56 rounded-lg border border-border bg-white py-1.5 shadow-sm">
          <div className="border-b border-border-soft px-3.5 py-2.5">
            <div className="truncate font-medium">{user?.fullName}</div>
            <div className="truncate text-[13px] text-ink-muted">{user?.email}</div>
          </div>
          <button
            onClick={() => {
              setOpen(false);
              logout();
              navigate({ to: "/login" });
            }}
            className="flex w-full items-center px-3.5 py-2.5 text-left text-[15px] hover:bg-hover"
          >
            Log out
          </button>
        </div>
      )}
    </div>
  );
}

function NavButton({
  to,
  label,
  icon: Icon,
  count,
}: {
  to: string;
  label: string;
  icon: React.ElementType;
  count?: number;
}) {
  return (
    <Link
      to={to}
      className="flex h-[34px] items-center justify-between gap-2 rounded px-2.5 text-[15px] text-ink-muted hover:bg-hover"
      activeProps={{ className: "!bg-brand-soft !text-brand font-medium" }}
      activeOptions={{ exact: to === "/" }}
    >
      <span className="flex items-center gap-2.5">
        <Icon size={16} />
        {label}
      </span>
      {count !== undefined && count > 0 && (
        <span className="font-mono text-[13px] text-ink-muted">{count}</span>
      )}
    </Link>
  );
}

export function PageHeader({
  title,
  description,
  actions,
}: {
  title: string;
  description?: string;
  actions?: React.ReactNode;
}) {
  return (
    <header className="flex items-end justify-between gap-6 px-14 pt-10 pb-6">
      <div>
        <h1 className="text-[36px]">{title}</h1>
        {description && <p className="mt-1 text-sm text-ink-muted">{description}</p>}
      </div>
      {actions && <div className="flex gap-2">{actions}</div>}
    </header>
  );
}

export function PrimaryButton({
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "flex h-9 items-center gap-2 rounded border border-brand bg-brand px-3.5 text-white hover:bg-brand-dark hover:border-brand-dark disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}

export function SecondaryButton({
  className,
  ...props
}: React.ButtonHTMLAttributes<HTMLButtonElement>) {
  return (
    <button
      className={cn(
        "flex h-9 items-center gap-2 rounded border border-border bg-white px-3.5 hover:bg-hover-strong disabled:opacity-50",
        className,
      )}
      {...props}
    />
  );
}

export function SectionCard({
  className,
  children,
}: {
  className?: string;
  children: React.ReactNode;
}) {
  return (
    <div className={cn("rounded-lg border border-border bg-white p-6", className)}>{children}</div>
  );
}
