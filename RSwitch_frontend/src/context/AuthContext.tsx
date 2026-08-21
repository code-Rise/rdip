import React, { createContext, useContext, useState } from "react";
import { Role } from "@/lib/roles";
import { apiFetch, setToken as persistToken, getToken } from "@/lib/api";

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
  login: (email: string, password: string) => Promise<void>;
  logout: () => void;
}

const AuthContext = createContext<AuthContextType | undefined>(undefined);

export const AuthProvider: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  const [user, setUser] = useState<UserProfile | null>(null);
  const [loaded, setLoaded] = useState(false);

  React.useEffect(() => {
    if (!getToken() || loaded) return;
    apiFetch("/auth/me")
      .then((data) => setUser(toProfile(data)))
      .catch(() => persistToken(null))
      .finally(() => setLoaded(true));
  }, [loaded]);

  const login = async (email: string, password: string) => {
    const form = new URLSearchParams({ username: email, password });
    const res = await fetch(
      `${import.meta.env.VITE_API_URL ?? "http://localhost:8000"}/auth/token`,
      {
        method: "POST",
        headers: { "Content-Type": "application/x-www-form-urlencoded" },
        body: form,
      },
    );
    if (!res.ok) throw new Error("Incorrect email or password");
    const { access_token } = await res.json();
    persistToken(access_token);
    const me = await apiFetch("/auth/me");
    setUser(toProfile(me));
  };

  const logout = () => {
    persistToken(null);
    setUser(null);
  };

  return (
    <AuthContext.Provider value={{ user, isAuthenticated: !!user, login, logout }}>
      {children}
    </AuthContext.Provider>
  );
};

export const useAuth = () => {
  const context = useContext(AuthContext);
  if (!context) throw new Error("useAuth must be used within an AuthProvider");
  return context;
};
