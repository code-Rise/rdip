import React, { createContext, useContext, useState } from "react";
import { Role } from "@/lib/roles";
import { apiFetch, login as apiLogin, setToken as persistToken, getToken } from "@/lib/api";

export interface UserProfile {
  email: string;
  fullName: string;
  role: Role;
  participantId: number | null;
}

const ROLE_MAP: Record<string, Role> = {
  Compliance: "compliance",
  Business: "business",
  Board: "board",
  "Technical / Admin": "technical",
  Participant: "participant",
};

function toProfile(data: any): UserProfile {
  return {
    email: data.email,
    fullName: data.full_name || data.email,
    role: ROLE_MAP[data.role] ?? "compliance",
    participantId: data.participant_id ?? null,
  };
}

interface AuthContextType {
  user: UserProfile | null;
  isAuthenticated: boolean;
  // False until the initial /auth/me check (or lack of a token) has
  // settled. A stale/expired token stays in localStorage until that
  // check completes, so callers must wait for this before deciding
  // whether to redirect to /login — otherwise a token that turns out to
  // be invalid never triggers a re-check, and the app just hangs on a
  // half-authenticated screen.
  initialized: boolean;
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [initialized, setInitialized] = useState(false);

  React.useEffect(() => {
    if (!getToken()) {
      setInitialized(true);
      return;
    }
    apiFetch("/auth/me")
      .then((data) => setUser(toProfile(data)))
      .catch(() => persistToken(null))
      .finally(() => setInitialized(true));
  }, []);

  const login = async (email: string, password: string) => {
    const accessToken = await apiLogin(email, password);
    persistToken(accessToken);
    const me = await apiFetch("/auth/me");
    setUser(toProfile(me));
  };

  const logout = () => {
    persistToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, initialized, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within an AuthProvider");
  return context;
};
