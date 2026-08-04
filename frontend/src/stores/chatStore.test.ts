/** 聊天状态管理单元测试 */

import { describe, it, expect, vi, beforeEach } from "vitest";

// Mock the api module
vi.mock("@/lib/api", () => ({
  default: {
    get: vi.fn(),
  },
}));

import { useChatStore } from "./chatStore";
import api from "@/lib/api";

function resetStore() {
  useChatStore.setState({
    currentSessionId: null,
    messages: [],
    isStreaming: false,
    streamingContent: "",
  });
}

describe("chatStore", () => {
  beforeEach(() => {
    vi.clearAllMocks();
    resetStore();
  });

  describe("setSession", () => {
    it("should update currentSessionId", () => {
      useChatStore.getState().setSession("session-123");

      const state = useChatStore.getState();
      expect(state.currentSessionId).toBe("session-123");
    });
  });

  describe("loadMessages", () => {
    it("should load messages for a session", async () => {
      const mockMessages = [
        {
          id: "msg-1",
          session_id: "session-1",
          role: "user",
          content: "你好",
          citations: [],
          created_at: "2024-01-01T00:00:00Z",
        },
        {
          id: "msg-2",
          session_id: "session-1",
          role: "assistant",
          content: "你好！",
          citations: [],
          created_at: "2024-01-01T00:00:01Z",
        },
      ];
      vi.mocked(api.get).mockResolvedValueOnce({
        data: { messages: mockMessages, total: 2 },
      });

      await useChatStore.getState().loadMessages("session-1");

      const state = useChatStore.getState();
      expect(state.currentSessionId).toBe("session-1");
      expect(state.messages).toEqual(mockMessages);
      expect(state.messages.length).toBe(2);
    });

    it("should clear messages on api error", async () => {
      vi.mocked(api.get).mockRejectedValueOnce(new Error("Not found"));

      // Set some initial messages
      useChatStore.setState({
        messages: [
          {
            id: "old-1",
            session_id: "s",
            role: "user",
            content: "old",
            citations: [],
            created_at: "",
          },
        ],
      });

      await useChatStore.getState().loadMessages("bad-session");

      const state = useChatStore.getState();
      expect(state.messages).toEqual([]);
    });
  });

  describe("addUserMessage", () => {
    it("should add user message and start streaming", () => {
      useChatStore.setState({ currentSessionId: "session-123" });

      const before = useChatStore.getState().messages.length;
      useChatStore.getState().addUserMessage("新问题");

      const state = useChatStore.getState();
      expect(state.messages.length).toBe(before + 1);
      expect(state.messages[0].role).toBe("user");
      expect(state.messages[0].content).toBe("新问题");
      expect(state.messages[0].session_id).toBe("session-123");
      expect(state.isStreaming).toBe(true);
      expect(state.streamingContent).toBe("");
    });

    it("should use empty session_id when currentSessionId is null", () => {
      useChatStore.getState().addUserMessage("test");

      const state = useChatStore.getState();
      expect(state.messages[0].session_id).toBe("");
    });
  });

  describe("appendStreamToken", () => {
    it("should append tokens to streamingContent", () => {
      useChatStore.getState().appendStreamToken("你");
      useChatStore.getState().appendStreamToken("好");

      expect(useChatStore.getState().streamingContent).toBe("你好");
    });

    it("should accumulate over multiple calls", () => {
      const tokens = ["这", "是", "一", "个", "测", "试"];
      for (const t of tokens) {
        useChatStore.getState().appendStreamToken(t);
      }

      expect(useChatStore.getState().streamingContent).toBe("这是一个测试");
    });
  });

  describe("finishStreaming", () => {
    it("should add assistant message and stop streaming", () => {
      useChatStore.setState({
        currentSessionId: "s-1",
        streamingContent: "完整回答内容",
      });

      const before = useChatStore.getState().messages.length;
      useChatStore.getState().finishStreaming("assistant-msg-1");

      const state = useChatStore.getState();
      expect(state.messages.length).toBe(before + 1);
      expect(state.messages[state.messages.length - 1].role).toBe("assistant");
      expect(state.messages[state.messages.length - 1].content).toBe("完整回答内容");
      expect(state.messages[state.messages.length - 1].id).toBe("assistant-msg-1");
      expect(state.isStreaming).toBe(false);
      expect(state.streamingContent).toBe("");
    });
  });

  describe("clearMessages", () => {
    it("should clear all messages and streaming content", () => {
      useChatStore.setState({
        messages: [
          {
            id: "1",
            session_id: "s",
            role: "user",
            content: "test",
            citations: [],
            created_at: "",
          },
        ],
        streamingContent: "partial",
      });

      useChatStore.getState().clearMessages();

      const state = useChatStore.getState();
      expect(state.messages).toEqual([]);
      expect(state.streamingContent).toBe("");
    });
  });
});
