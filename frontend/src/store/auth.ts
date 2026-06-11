import { create } from "zustand";
import { api } from "../lib/api";
import type { Role, User } from "../types/api";

type RegistrationPayload = {
  name: string;
  email: string;
  password: string;
  role: Role;
  department?: string;
  semester?: number;
};

type AuthState = {
  user: User | null;
  token: string | null;
  login: (email: string, password: string, role: Role) => Promise<void>;
  register: (payload: RegistrationPayload) => Promise<void>;
  logout: () => void;
};

export const useAuth = create<AuthState>((set) => ({
  user: JSON.parse(localStorage.getItem("library_user") || "null"),
  token: localStorage.getItem("library_token"),
  login: async (email, password, role) => {
    const { data } = await api.post("/auth/login", { email, password, role });
    localStorage.setItem("library_token", data.access_token);
    localStorage.setItem("library_user", JSON.stringify(data.user));
    set({ token: data.access_token, user: data.user });
  },
  register: async (payload) => {
    const { data } = await api.post("/auth/register", payload);
    localStorage.setItem("library_token", data.access_token);
    localStorage.setItem("library_user", JSON.stringify(data.user));
    set({ token: data.access_token, user: data.user });
  },
  logout: () => {
    localStorage.removeItem("library_token");
    localStorage.removeItem("library_user");
    set({ token: null, user: null });
  }
}));
