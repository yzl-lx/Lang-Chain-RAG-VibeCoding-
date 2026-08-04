/** 会话列表状态管理 */

import { create } from "zustand";
import api from "@/lib/api";

export interface Session {
  id: string;
  title: string;
  created_at: string;
  updated_at: string;
}

interface SessionState {
  sessions: Session[];
  loading: boolean;

  fetchSessions: () => Promise<void>;
  createSession: () => Promise<Session | null>;
  deleteSession: (id: string) => Promise<void>;
}

export const useSessionStore = create<SessionState>((set) => ({
  sessions: [],
  loading: false,

  fetchSessions: async () => {
    set({ loading: true });
    try {
      const { data } = await api.get("/sessions");
      set({ sessions: data.sessions, loading: false });
    } catch {
      set({ loading: false });
    }
  },

  createSession: async () => {
    try {
      const { data } = await api.post("/sessions", { title: "新的聊天" });
      set((state) => ({ sessions: [data, ...state.sessions] }));
      return data;
    } catch {
      return null;
    }
  },

  deleteSession: async (id) => {
    try {
      await api.delete(`/sessions/${id}`);
      set((state) => ({
        sessions: state.sessions.filter((s) => s.id !== id),
      }));
    } catch {
      // ignore
    }
  },

  reset: () => set({ sessions: [], loading: false }),
}));
