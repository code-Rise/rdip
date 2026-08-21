export type Role = "compliance" | "business" | "board" | "technical";

export type Capability = "M" | "V" | "X"; // manage, view, hidden

export const ROLES: { id: Role; label: string }[] = [
  { id: "compliance", label: "Compliance" },
  { id: "business", label: "Business" },
  { id: "board", label: "Board" },
  { id: "technical", label: "Technical / Admin" },
];

export type ModuleKey =
  | "overview"
  | "upload"
  | "participants"
  | "integrations"
  | "compliance"
  | "issues"
  | "settings";

export const CAPS: Record<ModuleKey, Record<Role, Capability>> = {
  overview: { compliance: "V", business: "V", board: "V", technical: "V" },
  upload: { compliance: "M", business: "X", board: "X", technical: "M" },
  participants: { compliance: "V", business: "V", board: "V", technical: "M" },
  integrations: { compliance: "M", business: "V", board: "V", technical: "M" },
  compliance: { compliance: "M", business: "V", board: "V", technical: "V" },
  issues: { compliance: "M", business: "M", board: "V", technical: "M" },
  settings: { compliance: "X", business: "X", board: "X", technical: "M" },
};

export const can = (role: Role, mod: ModuleKey): Capability => CAPS[mod]?.[role] ?? "X";
export const visible = (role: Role, mod: ModuleKey) => can(role, mod) !== "X";
export const canManage = (role: Role, mod: ModuleKey) => can(role, mod) === "M";
