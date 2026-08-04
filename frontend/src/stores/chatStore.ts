/** 聊天状态管理 - Zustand */

import { create } from "zustand";
import api from "@/lib/api";

export interface Citation {
  chunk_id: string;
  document_name: string;
  chunk_text: string;
  relevance_score: number;
  index: number;
}

export interface Message {
  id: string;
  session_id: string;
  role: "user" | "assistant";
  content: string;
  token_count?: number;
  feedback?: string;
  citations: Citation[];
  created_at: string;
}

interface ChatState {
  currentSessionId: string | null;
  messages: Message[];
  isStreaming: boolean;
  streamingContent: string;
  /** 流式传输过程中收集的引用来源，应答完成时绑定到消息 */
  streamingCitations: Citation[];

  setSession: (id: string) => void;
  loadMessages: (sessionId: string) => Promise<void>;
  addUserMessage: (content: string) => void;
  appendStreamToken: (token: string) => void;
  appendCitation: (citation: Citation) => void;
  finishStreaming: (messageId: string) => void;
  clearMessages: () => void;
}

export const useChatStore = create<ChatState>((set, get) => ({
  currentSessionId: null,
  messages: [],
  isStreaming: false,
  streamingContent: "",
  streamingCitations: [],

  setSession: (id) => set({ currentSessionId: id }),

  loadMessages: async (sessionId) => {
    try {
      const { data } = await api.get(`/sessions/${sessionId}/messages`);
      set({ messages: data.messages, currentSessionId: sessionId });
    } catch {
      set({ messages: [] });
    }
  },

  addUserMessage: (content) => {
    const { currentSessionId, messages } = get();
    const userMsg: Message = {
      id: `temp-${Date.now()}`,
      session_id: currentSessionId || "",
      role: "user",
      content,
      citations: [],
      created_at: new Date().toISOString(),
    };
    set({
      messages: [...messages, userMsg],
      isStreaming: true,
      streamingContent: "",
      streamingCitations: [],  // 新消息开始时清空上一轮引用
    });
  },

  appendStreamToken: (token) => {
    set((state) => ({
      streamingContent: state.streamingContent + token,
    }));
  },

  /** 收集流式传输中 SSE citation 事件发送的引用数据 */
  appendCitation: (citation) => {
    set((state) => ({
      streamingCitations: [...state.streamingCitations, citation],
    }));
  },

  finishStreaming: (messageId) => {
    const { messages, streamingContent, streamingCitations, currentSessionId } = get();
    const assistantMsg: Message = {
      id: messageId,
      session_id: currentSessionId || "",
      role: "assistant",
      content: streamingContent,
      citations: streamingCitations,  // 使用流式过程中收集的引用数据
      created_at: new Date().toISOString(),
    };
    set({
      messages: [...messages, assistantMsg],
      isStreaming: false,
      streamingContent: "",
      streamingCitations: [],
    });
  },

  clearMessages: () => set({ messages: [], streamingContent: "" }),
  reset: () => set({
    currentSessionId: null,
    messages: [],
    isStreaming: false,
    streamingContent: "",
    streamingCitations: [],
  }),
}));
