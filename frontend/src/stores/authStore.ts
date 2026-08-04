/** 认证状态管理 - Zustand */

import { create } from "zustand";
import api from "@/lib/api";
import { useChatStore } from "./chatStore";
import { useSessionStore } from "./sessionStore";

/** 切换账号时清空旧用户的聊天数据 */
function clearUserData() {
  useChatStore.getState().reset();
  useSessionStore.getState().reset();
}

interface User {
  id: string;
  username: string;
  role: string;
  is_active: boolean;
}

interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  loading: boolean;

  login: (username: string, password: string) => Promise<void>;
  register: (username: string, password: string) => Promise<void>;
  logout: () => Promise<void>;
  fetchMe: () => Promise<void>;
  changePassword: (oldPassword: string, newPassword: string) => Promise<void>;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: null,
  isAuthenticated: false,
  loading: true,

  login: async (username, password) => {
    clearUserData();  // 清空上一账号的聊天数据
    const { data } = await api.post("/auth/login", { username, password }, {
      withCredentials: true,
    });
    localStorage.setItem("access_token", data.access_token);
    set({ user: data.user, isAuthenticated: true });
  },

  register: async (username, password) => {
    await api.post("/auth/register", { username, password });
  },

  logout: async () => {
    try {
      await api.post("/auth/logout", {}, { withCredentials: true });
    } catch {
      // 忽略错误
    }
    localStorage.removeItem("access_token");
    clearUserData();  // 清空聊天数据
    set({ user: null, isAuthenticated: false });
  },

  fetchMe: async () => {
    try {
      const token = localStorage.getItem("access_token");
      if (!token) {
        set({ loading: false });
        return;
      }
      const { data } = await api.get("/auth/me");
      set({ user: data, isAuthenticated: true, loading: false });
    } catch {
      localStorage.removeItem("access_token");
      set({ user: null, isAuthenticated: false, loading: false });
    }
  },

  changePassword: async (oldPassword, newPassword) => {
    await api.post("/auth/change-password", { old_password: oldPassword, new_password: newPassword });
  },
}));
