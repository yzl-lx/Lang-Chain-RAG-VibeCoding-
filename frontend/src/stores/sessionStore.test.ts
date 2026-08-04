/** 会话列表状态管理单元测试 */

import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock the api module
vi.mock("@/lib/api", () => ({
  default: {
    get: vi.fn(),
    post: vi.fn(),
    delete: vi.fn(),
  },
}));

import { useSessionStore } from "./sessionStore";
import api from "@/lib/api";

function resetStore() {
  useSessionStore.setState({
    sessions: [],
    loading: false,
  });
}

describe("sessionStore", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    resetStore();
  });

  describe("fetchSessions", () => {
    it("should fetch and set sessions", async () => {
      const mockSessions = [
        {
          id: "s1",
          title: "会话1",
          created_at: "2024-01-01T00:00:00Z",
          updated_at: "2024-01-02T00:00:00Z",
        },
        {
          id: "s2",
          title: "会话2",
          created_at: "2024-01-03T00:00:00Z",
          updated_at: "2024-01-04T00:00:00Z",
        },
      ];
      vi.mocked(api.get).mockResolvedValueOnce({
        data: { sessions: mockSessions, total: 2 },
      });

      await useSessionStore.getState().fetchSessions();

      const state = useSessionStore.getState();
      expect(state.sessions).toEqual(mockSessions);
      expect(state.sessions.length).toBe(2);
      expect(state.loading).toBe(false);
    });

    it("should set loading to true during fetch", async () => {
      vi.mocked(api.get).mockResolvedValueOnce({
        data: { sessions: [], total: 0 },
      });

      // Start fetch - check loading state
      const promise = useSessionStore.getState().fetchSessions();
      expect(useSessionStore.getState().loading).toBe(true);

      await promise;

      expect(useSessionStore.getState().loading).toBe(false);
    });

    it("should handle api errors gracefully", async () => {
      vi.mocked(api.get).mockRejectedValueOnce(new Error("Network error"));

      await useSessionStore.getState().fetchSessions();

      const state = useSessionStore.getState();
      expect(state.sessions).toEqual([]);
      expect(state.loading).toBe(false);
    });

    it("should handle empty sessions list", async () => {
      vi.mocked(api.get).mockResolvedValueOnce({
        data: { sessions: [], total: 0 },
      });

      await useSessionStore.getState().fetchSessions();

      const state = useSessionStore.getState();
      expect(state.sessions).toEqual([]);
      expect(state.sessions.length).toBe(0);
    });
  });

  describe("createSession", () => {
    it("should create session and prepend to list", async () => {
      const newSession = {
        id: "new-s1",
        title: "新的聊天",
        created_at: "2024-01-01T00:00:00Z",
        updated_at: "2024-01-01T00:00:00Z",
      };
      vi.mocked(api.post).mockResolvedValueOnce({ data: newSession });

      // Pre-populate with one session
      useSessionStore.setState({
        sessions: [
          {
            id: "old-s1",
            title: "旧会话",
            created_at: "",
            updated_at: "",
          },
        ],
      });

      const result = await useSessionStore.getState().createSession();

      expect(result).toEqual(newSession);
      expect(api.post).toHaveBeenCalledWith("/sessions", {
        title: "新的聊天",
      });

      const state = useSessionStore.getState();
      expect(state.sessions.length).toBe(2);
      expect(state.sessions[0].id).toBe("new-s1"); // Should be first
    });

    it("should return null on api error", async () => {
      vi.mocked(api.post).mockRejectedValueOnce(new Error("Server error"));

      const result = await useSessionStore.getState().createSession();

      expect(result).toBeNull();
    });
  });

  describe("deleteSession", () => {
    it("should remove session from list", async () => {
      vi.mocked(api.delete).mockResolvedValueOnce({});

      useSessionStore.setState({
        sessions: [
          { id: "s1", title: "会话1", created_at: "", updated_at: "" },
          { id: "s2", title: "会话2", created_at: "", updated_at: "" },
          { id: "s3", title: "会话3", created_at: "", updated_at: "" },
        ],
      });

      await useSessionStore.getState().deleteSession("s2");

      const state = useSessionStore.getState();
      expect(state.sessions.length).toBe(2);
      expect(state.sessions.map((s) => s.id)).toEqual(["s1", "s3"]);
    });

    it("should call api.delete with correct session id", async () => {
      vi.mocked(api.delete).mockResolvedValueOnce({});

      await useSessionStore.getState().deleteSession("target-id");

      expect(api.delete).toHaveBeenCalledWith("/sessions/target-id");
    });

    it("should handle delete on non-existent session gracefully", async () => {
      vi.mocked(api.delete).mockRejectedValueOnce(new Error("Not found"));

      useSessionStore.setState({
        sessions: [{ id: "s1", title: "会话1", created_at: "", updated_at: "" }],
      });

      await useSessionStore.getState().deleteSession("non-existent");

      const state = useSessionStore.getState();
      expect(state.sessions.length).toBe(1); // Unchanged
    });
  });
});
