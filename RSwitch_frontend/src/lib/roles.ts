export type Role = "compliance" | "business" | "board" | "technical" | "participant";

export type Capability = "M" | "V" | "X"; // manage, view, hidden

// "participant" is not offered in the demo role-switcher — it's only ever
// the real role of a participant-scoped login, never something a staff
// user switches into.
export const ROLES: { id: Role; label: string }[] = [
  { id: "compliance", label: "Compliance" },
  { id: "business", label: "Business" },
  { id: "board", label: "Board" },
  { id: "technical", label: "Technical / Admin" },
];

export type ModuleKey =
  | "overview"
  | "participants"
  | "submissions"
  | "integrations"
  | "compliance"
  | "issues"
  | "settings"
  | "myPortal";

export const CAPS: Record<ModuleKey, Record<Role, Capability>> = {
  overview: { compliance: "V", business: "V", board: "V", technical: "V", participant: "X" },
  participants: { compliance: "V", business: "V", board: "V", technical: "M", participant: "X" },
  submissions: { compliance: "V", business: "V", board: "V", technical: "V", participant: "X" },
  integrations: { compliance: "M", business: "V", board: "V", technical: "M", participant: "X" },
  compliance: { compliance: "M", business: "V", board: "V", technical: "V", participant: "X" },
  issues: { compliance: "M", business: "M", board: "V", technical: "M", participant: "X" },
  settings: { compliance: "X", business: "X", board: "X", technical: "M", participant: "X" },
  myPortal: { compliance: "X", business: "X", board: "X", technical: "X", participant: "V" },
};

export const can = (role: Role, mod: ModuleKey): Capability => CAPS[mod]?.[role] ?? "X";
export const visible = (role: Role, mod: ModuleKey) => can(role, mod) !== "X";
export const canManage = (role: Role, mod: ModuleKey) => can(role, mod) === "M";
