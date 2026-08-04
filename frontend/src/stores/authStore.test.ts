/** 认证状态管理单元测试 */

import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock localStorage — vitest 4.x jsdom may not provide a full Storage implementation
const localStorageMock = (() => {
  let store: Record<string, string> = {};
  return {
    getItem: vi.fn((key: string) => store[key] ?? null),
    setItem: vi.fn((key: string, value: string) => { store[key] = value; }),
    removeItem: vi.fn((key: string) => { delete store[key]; }),
    clear: vi.fn(() => { store = {}; }),
  };
})();

Object.defineProperty(globalThis, "localStorage", {
  value: localStorageMock,
  writable: true,
});

// Mock the api module
vi.mock("@/lib/api", () => ({
  default: {
    post: vi.fn(),
    get: vi.fn(),
  },
}));

import { useAuthStore } from "./authStore";
import api from "@/lib/api";

// Helper to reset the store before each test
function resetStore() {
  useAuthStore.setState({
    user: null,
    isAuthenticated: false,
    loading: true,
  });
}

describe("authStore", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    localStorageMock.clear();
    resetStore();
  });

  describe("login", () => {
    it("should set user and isAuthenticated on successful login", async () => {
      const mockUser = {
        id: "user-1",
        username: "testuser",
        role: "user",
        is_active: true,
      };
      vi.mocked(api.post).mockResolvedValueOnce({
        data: { access_token: "test-token", user: mockUser },
      });

      await useAuthStore.getState().login("testuser", "password123");

      expect(localStorage.getItem("access_token")).toBe("test-token");

      const state = useAuthStore.getState();
      expect(state.user).toEqual(mockUser);
      expect(state.isAuthenticated).toBe(true);
    });

    it("should call api.post with correct arguments", async () => {
      vi.mocked(api.post).mockResolvedValueOnce({
        data: {
          access_token: "token",
          user: { id: "1", username: "u", role: "user", is_active: true },
        },
      });

      await useAuthStore.getState().login("alice", "secret");

      expect(api.post).toHaveBeenCalledWith(
        "/auth/login",
        { username: "alice", password: "secret" },
        { withCredentials: true }
      );
    });

    it("should propagate errors from api", async () => {
      const error = new Error("Network error");
      vi.mocked(api.post).mockRejectedValueOnce(error);

      await expect(
        useAuthStore.getState().login("user", "wrong")
      ).rejects.toThrow("Network error");
    });
  });

  describe("register", () => {
    it("should call api.post with registration data", async () => {
      vi.mocked(api.post).mockResolvedValueOnce({ data: { message: "注册成功" } });

      await useAuthStore.getState().register("newuser", "password123");

      expect(api.post).toHaveBeenCalledWith("/auth/register", {
        username: "newuser",
        password: "password123",
      });
    });
  });

  describe("logout", () => {
    it("should clear user state and remove token", async () => {
      // Set initial logged-in state
      useAuthStore.setState({
        user: { id: "1", username: "user", role: "user", is_active: true },
        isAuthenticated: true,
      });
      localStorage.setItem("access_token", "existing-token");

      vi.mocked(api.post).mockResolvedValueOnce({ data: { message: "已退出登录" } });

      await useAuthStore.getState().logout();

      expect(localStorage.getItem("access_token")).toBeNull();

      const state = useAuthStore.getState();
      expect(state.user).toBeNull();
      expect(state.isAuthenticated).toBe(false);
    });

    it("should still clear state even if api call fails", async () => {
      useAuthStore.setState({
        user: { id: "1", username: "user", role: "user", is_active: true },
        isAuthenticated: true,
      });
      localStorage.setItem("access_token", "existing-token");

      vi.mocked(api.post).mockRejectedValueOnce(new Error("Network error"));

      await useAuthStore.getState().logout();

      expect(localStorage.getItem("access_token")).toBeNull();
      const state = useAuthStore.getState();
      expect(state.user).toBeNull();
      expect(state.isAuthenticated).toBe(false);
    });
  });

  describe("fetchMe", () => {
    it("should set loading to false if no token found", async () => {
      await useAuthStore.getState().fetchMe();

      const state = useAuthStore.getState();
      expect(state.loading).toBe(false);
      expect(state.isAuthenticated).toBe(false);
    });

    it("should set user on successful fetch", async () => {
      localStorage.setItem("access_token", "valid-token");
      const mockUser = {
        id: "user-1",
        username: "testuser",
        role: "user",
        is_active: true,
      };
      vi.mocked(api.get).mockResolvedValueOnce({ data: mockUser });

      await useAuthStore.getState().fetchMe();

      const state = useAuthStore.getState();
      expect(state.user).toEqual(mockUser);
      expect(state.isAuthenticated).toBe(true);
      expect(state.loading).toBe(false);
    });

    it("should clear token on failed fetch", async () => {
      localStorage.setItem("access_token", "invalid-token");
      vi.mocked(api.get).mockRejectedValueOnce(new Error("Unauthorized"));

      await useAuthStore.getState().fetchMe();

      expect(localStorage.getItem("access_token")).toBeNull();
      const state = useAuthStore.getState();
      expect(state.user).toBeNull();
      expect(state.isAuthenticated).toBe(false);
      expect(state.loading).toBe(false);
    });
  });

  describe("changePassword", () => {
    it("should call api.post with correct password data", async () => {
      vi.mocked(api.post).mockResolvedValueOnce({
        data: { message: "密码修改成功" },
      });

      await useAuthStore.getState().changePassword("old123", "new456");

      expect(api.post).toHaveBeenCalledWith("/auth/change-password", {
        old_password: "old123",
        new_password: "new456",
      });
    });
  });
});
