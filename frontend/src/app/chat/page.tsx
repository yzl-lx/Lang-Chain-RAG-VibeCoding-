/** 聊天问答主页面 */

"use client";

import { useEffect, useState, useRef } from "react";
import { useRouter } from "next/navigation";
import {
  Layout, Button, Input, Typography, Space, App, Spin,
  Tag, Popover, Avatar,
} from "antd";
import {
  RobotOutlined, FileTextOutlined, SendOutlined,
} from "@ant-design/icons";
import { useAuthStore } from "@/stores/authStore";
import { useSessionStore } from "@/stores/sessionStore";
import { useChatStore } from "@/stores/chatStore";
import SessionSidebar from "@/components/session/SessionSidebar";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";

const { Content } = Layout;
const { TextArea } = Input;
const { Text, Title } = Typography;

export default function ChatPage() {
  const router = useRouter();
  const { isAuthenticated, loading: authLoading } = useAuthStore();
  const { sessions, fetchSessions, createSession, deleteSession } = useSessionStore();
  const {
    currentSessionId, messages, isStreaming, streamingContent,
    setSession, loadMessages, addUserMessage, appendStreamToken,
    appendCitation, finishStreaming, clearMessages,
  } = useChatStore();
  const { message } = App.useApp();

  const [inputValue, setInputValue] = useState("");
  const [sending, setSending] = useState(false);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const eventSourceRef = useRef<AbortController | null>(null);

  // 认证检查
  useEffect(() => {
    if (!authLoading && !isAuthenticated) {
      router.replace("/login");
    }
  }, [authLoading, isAuthenticated, router]);

  // 加载会话列表
  useEffect(() => {
    if (isAuthenticated) {
      fetchSessions();
    }
  }, [isAuthenticated, fetchSessions]);

  // 自动滚动到底部
  useEffect(() => {
    messagesEndRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [messages, streamingContent]);

  // SSE 连接清理 — 组件卸载时中断正在进行的流式请求
  useEffect(() => {
    return () => {
      eventSourceRef.current?.abort();
    };
  }, []);

  /** 新建会话：清空当前消息并创建新会话 */
  const handleNewChat = async () => {
    clearMessages();
    const session = await createSession();
    if (session) {
      setSession(session.id);
    }
  };

  /** 切换会话：加载对应会话的历史消息 */
  const handleSelectSession = (sessionId: string) => {
    setSession(sessionId);
    loadMessages(sessionId);
  };

  /** 删除会话：调用 API 删除，若为当前会话则清空消息区 */
  const handleDeleteSession = async (sessionId: string) => {
    await deleteSession(sessionId);
    if (currentSessionId === sessionId) {
      clearMessages();
    }
  };

  /** 发送问题并消费 SSE 流式响应 */
  const handleSend = async () => {
    const question = inputValue.trim();
    if (!question || sending || isStreaming) return;

    // 如果没有当前会话，先创建
    let sessionId = currentSessionId;
    if (!sessionId) {
      const session = await createSession();
      if (!session) {
        message.error("创建会话失败");
        return;
      }
      sessionId = session.id;
      setSession(sessionId);
    }

    setInputValue("");
    setSending(true);
    addUserMessage(question);

    try {
      const token = localStorage.getItem("access_token");
      const controller = new AbortController();
      eventSourceRef.current = controller;

      const response = await fetch(`/api/v1/sessions/${sessionId}/chat`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          "Authorization": `Bearer ${token}`,
        },
        body: JSON.stringify({ question }),
        signal: controller.signal,
      });

      const reader = response.body?.getReader();
      if (!reader) throw new Error("无法读取响应流");

      const decoder = new TextDecoder();
      let buffer = "";
      let finalMessageId = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (line.startsWith("data: ")) {
            try {
              const data = JSON.parse(line.slice(6));
              // 区分 SSE 事件类型：token → 流式渲染, citation → 收集引用, done → 结束
              if (line.includes("event: token") || data.content) {
                appendStreamToken(data.content);
              } else if (line.includes("event: citation") || (data.chunk_id && data.document_name)) {
                appendCitation(data);
              } else if (line.includes("event: done") || data.message_id) {
                finalMessageId = data.message_id;
              }
            } catch {
              // skip parse errors — 个别行解析失败不影响整体流
            }
          }
        }
      }

      if (finalMessageId) {
        finishStreaming(finalMessageId);
      } else {
        finishStreaming(`local-${Date.now()}`);
      }

      // 刷新会话列表（更新标题）
      fetchSessions();

    } catch (err: any) {
      if (err.name !== "AbortError") {
        message.error("发送失败: " + (err.message || "未知错误"));
      }
    } finally {
      setSending(false);
    }
  };

  /** 键盘快捷键：Enter 发送，Shift+Enter 换行 */
  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  // 认证加载中
  if (authLoading) {
    return (
      <div style={{ display: "flex", justifyContent: "center", alignItems: "center", height: "100vh" }}>
        <Spin size="large" />
      </div>
    );
  }

  return (
    <Layout style={{ height: "100vh" }}>
      {/* 会话侧边栏 — 独立组件 */}
      <SessionSidebar
        currentSessionId={currentSessionId}
        onSelectSession={handleSelectSession}
        onDeleteSession={handleDeleteSession}
        onNewChat={handleNewChat}
      />

      {/* 聊天主区域 */}
      <Content style={{ display: "flex", flexDirection: "column", height: "100vh", background: "#fff" }}>
        {/* 顶部标题栏 */}
        <div style={{ padding: "12px 24px", borderBottom: "1px solid #f0f0f0", background: "#fafafa" }}>
          <Title level={4} style={{ margin: 0 }}>
            {currentSessionId
              ? sessions.find(s => s.id === currentSessionId)?.title || "聊天"
              : "新建会话"}
          </Title>
        </div>

        {/* 消息列表 */}
        <div style={{ flex: 1, overflow: "auto", padding: "24px" }}>
          {messages.length === 0 && !isStreaming && (
            <div style={{ textAlign: "center", marginTop: "30vh" }}>
              <RobotOutlined style={{ fontSize: 64, color: "#d9d9d9" }} />
              <Title level={3} type="secondary">RAG 知识库问答</Title>
              <Text type="secondary">
                基于 LangChain + 通义千问 + pgvector 的企业级知识库问答系统
              </Text>
            </div>
          )}

          {messages.map((msg) => (
            <div key={msg.id} style={{ marginBottom: 24 }}>
              {msg.role === "user" ? (
                <div style={{ display: "flex", justifyContent: "flex-end" }}>
                  <div style={{
                    maxWidth: "70%",
                    padding: "12px 16px",
                    borderRadius: 12,
                    background: "#1677ff",
                    color: "#fff",
                  }}>
                    <Text style={{ color: "#fff", whiteSpace: "pre-wrap" }}>{msg.content}</Text>
                  </div>
                </div>
              ) : (
                <div style={{ display: "flex", gap: 12 }}>
                  <Avatar icon={<RobotOutlined />} style={{ background: "#52c41a" }} />
                  <div style={{ maxWidth: "70%" }}>
                    <div style={{
                      padding: "12px 16px",
                      borderRadius: 12,
                      background: "#f5f5f5",
                    }}>
                      <ReactMarkdown remarkPlugins={[remarkGfm]}>
                        {msg.content}
                      </ReactMarkdown>
                      {/* 引用来源 — 点击弹出分块原文卡片 */}
                      {msg.citations && msg.citations.length > 0 && (
                        <div style={{ marginTop: 12, borderTop: "1px solid #e8e8e8", paddingTop: 8 }}>
                          <Text type="secondary" style={{ fontSize: 12 }}>
                            <FileTextOutlined /> 引用来源 ({msg.citations.length}):
                          </Text>
                          {msg.citations.map((cit, idx) => (
                            <Popover
                              key={idx}
                              content={
                                <div style={{ maxWidth: 360 }}>
                                  <Text style={{ fontSize: 12 }}>{cit.chunk_text}</Text>
                                </div>
                              }
                              title={cit.document_name}
                            >
                              <Tag color="blue" style={{ cursor: "pointer", marginTop: 4 }}>
                                [{cit.index}] {cit.document_name?.slice(0, 20)}
                              </Tag>
                            </Popover>
                          ))}
                        </div>
                      )}
                    </div>
                  </div>
                </div>
              )}
            </div>
          ))}

          {/* 流式渲染中的消息 — 实时显示 LLM 输出 */}
          {isStreaming && streamingContent && (
            <div style={{ display: "flex", gap: 12, marginBottom: 24 }}>
              <Avatar icon={<RobotOutlined />} style={{ background: "#52c41a" }} />
              <div style={{
                maxWidth: "70%",
                padding: "12px 16px",
                borderRadius: 12,
                background: "#f5f5f5",
              }}>
                <ReactMarkdown remarkPlugins={[remarkGfm]}>
                  {streamingContent}
                </ReactMarkdown>
                {/* 闪烁光标 — 提示用户流式生成仍在进行 */}
                <span style={{
                  display: "inline-block",
                  width: 8,
                  height: 16,
                  background: "#1677ff",
                  animation: "blink 1s infinite",
                  verticalAlign: "text-bottom",
                }} />
              </div>
            </div>
          )}

          {sending && !streamingContent && (
            <div style={{ textAlign: "center" }}>
              <Spin><div style={{ padding: 24, textAlign: "center" }}>正在思考...</div></Spin>
            </div>
          )}

          <div ref={messagesEndRef} />
        </div>

        {/* 输入区域 */}
        <div style={{ padding: "16px 24px", borderTop: "1px solid #f0f0f0" }}>
          <div style={{ display: "flex", gap: 12, alignItems: "flex-end" }}>
            <TextArea
              value={inputValue}
              onChange={(e) => setInputValue(e.target.value)}
              onKeyDown={handleKeyDown}
              placeholder="输入你的问题... (Shift+Enter 换行)"
              autoSize={{ minRows: 1, maxRows: 4 }}
              disabled={sending || isStreaming}
              style={{ flex: 1 }}
            />
            <Button
              type="primary"
              icon={<SendOutlined />}
              onClick={handleSend}
              loading={sending || isStreaming}
              disabled={!inputValue.trim()}
              size="large"
            >
              发送
            </Button>
          </div>
          <Text type="secondary" style={{ fontSize: 11, marginTop: 4, display: "block" }}>
            ⚡ 基于通义千问 + RAG 检索增强生成 | 回答基于知识库内容
          </Text>
        </div>
      </Content>
    </Layout>
  );
}
