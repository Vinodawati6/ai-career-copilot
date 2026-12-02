import React, { useEffect, useRef, useState } from "react";
import { Bot, Loader2, MessageSquarePlus, Send, Sparkles, Trash2, User as UserIcon } from "lucide-react";
import { API_BASE, api, getApiError } from "../lib/api";
import { useToast } from "../context/ToastContext";
import { GlassCard } from "../components/ui/GlassCard";
import { SimpleMarkdown } from "../components/ui/SimpleMarkdown";
import type { ChatConversation, ChatMessage } from "../types";

const STARTER_PROMPTS = [
  "Analyze my current strengths and gaps for my target role.",
  "How can I improve my resume bullets without exaggerating my experience?",
  "Build me a focused 2-week interview prep plan based on my skills.",
  "Which portfolio project would add the strongest credibility to my profile?",
];

export const CareerChatPage: React.FC = () => {
  const { notify } = useToast();
  const [conversations, setConversations] = useState<ChatConversation[]>([]);
  const [activeConv, setActiveConv] = useState<ChatConversation | null>(null);
  const [input, setInput] = useState("");
  const [sending, setSending] = useState(false);
  const [streamingText, setStreamingText] = useState("");
  const bottomRef = useRef<HTMLDivElement>(null);

  const loadConversations = async (selectId?: number) => {
    try {
      const { data } = await api.get<ChatConversation[]>("/chat/conversations");
      setConversations(data);
      if (selectId) {
        const found = data.find((c) => c.id === selectId);
        if (found) setActiveConv(found);
      } else if (data.length > 0 && !activeConv) {
        setActiveConv(data[0]);
      }
    } catch (err) {
      notify(getApiError(err, "Could not load chat history."), "error");
    }
  };

  useEffect(() => {
    loadConversations();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ behavior: "smooth" });
  }, [activeConv?.messages.length, streamingText]);

  const sendMessage = async (textToSend?: string) => {
    const msg = (textToSend ?? input).trim();
    if (!msg || sending) return;
    setInput("");
    setSending(true);
    setStreamingText("");

    const tempUserMsg: ChatMessage = {
      id: Date.now(),
      conversation_id: activeConv?.id || 0,
      role: "user",
      content: msg,
      suggested_questions: [],
      provider_used: "user",
      tokens_used: 0,
      created_at: new Date().toISOString(),
    };

    setActiveConv((prev) =>
      prev
        ? { ...prev, messages: [...prev.messages, tempUserMsg] }
        : { id: 0, title: msg.slice(0, 40), created_at: "", updated_at: "", messages: [tempUserMsg] }
    );

    try {
      const token = localStorage.getItem("copilot_token");
      const resp = await fetch(`${API_BASE}/chat/stream`, {
        method: "POST",
        headers: {
          "Content-Type": "application/json",
          ...(token ? { Authorization: `Bearer ${token}` } : {}),
        },
        body: JSON.stringify({
          conversation_id: activeConv && activeConv.id > 0 ? activeConv.id : null,
          message: msg,
        }),
      });

      if (!resp.ok || !resp.body) {
        let errMsg = "Streaming request failed";
        try {
          const errJson = await resp.json();
          if (errJson?.detail) errMsg = String(errJson.detail);
        } catch {
          // ignore non-JSON error body
        }
        throw new Error(errMsg);
      }

      const reader = resp.body.getReader();
      const decoder = new TextDecoder();
      let convId = activeConv?.id || 0;
      let buffer = "";

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;
        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split("\n");
        buffer = lines.pop() || "";

        for (const line of lines) {
          if (!line.startsWith("data: ")) continue;
          try {
            const evt = JSON.parse(line.slice(6));
            if (evt.type === "meta") {
              convId = evt.conversation_id;
            } else if (evt.type === "delta") {
              setStreamingText((prev) => prev + evt.content);
            } else if (evt.type === "done") {
              convId = evt.conversation_id;
            }
          } catch {
            // ignore partial JSON frames
          }
        }
      }

      setStreamingText("");
      await loadConversations(convId);
    } catch (err) {
      setStreamingText("");
      notify(getApiError(err, "Failed to send message."), "error");
    } finally {
      setSending(false);
    }
  };

  const deleteConv = async (id: number) => {
    try {
      await api.delete(`/chat/conversations/${id}`);
      if (activeConv?.id === id) setActiveConv(null);
      await loadConversations();
      notify("Conversation deleted.", "info");
    } catch (err) {
      notify(getApiError(err, "Could not delete conversation."), "error");
    }
  };

  const lastAssistant = [...(activeConv?.messages || [])].reverse().find((m) => m.role === "assistant");

  return (
    <div className="grid h-[calc(100vh-8rem)] gap-5 lg:grid-cols-12">
      {/* Sidebar */}
      <GlassCard className="flex flex-col p-4 lg:col-span-3">
        <button
          onClick={() => setActiveConv(null)}
          className="btn-primary mb-4 w-full py-2.5 text-xs"
        >
          <MessageSquarePlus className="h-4 w-4" /> New Mentor Session
        </button>
        <div className="flex-1 space-y-1.5 overflow-y-auto">
          {conversations.map((c) => (
            <div
              key={c.id}
              onClick={() => setActiveConv(c)}
              className={`flex cursor-pointer items-center justify-between rounded-xl border px-3 py-2.5 text-xs transition ${
                activeConv?.id === c.id
                  ? "border-violet-500/40 bg-violet-500/15 text-white"
                  : "border-transparent bg-white/5 text-slate-400 hover:text-white"
              }`}
            >
              <span className="truncate">{c.title}</span>
              <button
                onClick={(e) => {
                  e.stopPropagation();
                  deleteConv(c.id);
                }}
                className="ml-2 text-slate-500 hover:text-rose-400"
              >
                <Trash2 className="h-3.5 w-3.5" />
              </button>
            </div>
          ))}
        </div>
      </GlassCard>

      {/* Main Chat Panel */}
      <GlassCard className="flex flex-col p-0 lg:col-span-9 overflow-hidden">
        <div className="flex items-center justify-between border-b border-white/10 px-6 py-4">
          <div className="flex items-center gap-2.5">
            <div className="flex h-9 w-9 items-center justify-center rounded-xl bg-violet-500/20 text-violet-300">
              <Bot className="h-5 w-5" />
            </div>
            <div>
              <h2 className="font-display text-base font-semibold text-white">AI Career Mentor</h2>
              <p className="text-xs text-slate-400">
                Grounded in your profile, resume, skills, and applications • Never invents credentials
              </p>
            </div>
          </div>
        </div>

        <div className="flex-1 space-y-4 overflow-y-auto p-6">
          {!activeConv || activeConv.messages.length === 0 ? (
            <div className="flex h-full flex-col items-center justify-center text-center">
              <Sparkles className="mb-3 h-10 w-10 text-violet-400" />
              <h3 className="font-display text-lg font-semibold text-white">Ask Your Career Mentor Anything</h3>
              <p className="mt-1 max-w-md text-xs text-slate-400">
                I automatically reference your uploaded resume, target roles, missing keywords, and active roadmap.
              </p>
              <div className="mt-6 grid max-w-xl gap-2 sm:grid-cols-2">
                {STARTER_PROMPTS.map((q) => (
                  <button
                    key={q}
                    onClick={() => sendMessage(q)}
                    className="rounded-xl border border-white/10 bg-slate-950/70 p-3 text-left text-xs text-slate-300 transition hover:border-violet-500/40 hover:text-white"
                  >
                    {q}
                  </button>
                ))}
              </div>
            </div>
          ) : (
            <>
              {activeConv.messages.map((m) => (
                <div key={m.id} className={`flex gap-3 ${m.role === "user" ? "justify-end" : "justify-start"}`}>
                  {m.role === "assistant" && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-600/25 text-violet-300">
                      <Bot className="h-4 w-4" />
                    </div>
                  )}
                  <div
                    className={`max-w-[80%] rounded-2xl px-4 py-3 text-sm leading-relaxed ${
                      m.role === "user"
                        ? "whitespace-pre-wrap bg-gradient-to-r from-violet-600 to-blue-600 text-white"
                        : "border border-white/10 bg-slate-950/75 text-slate-200"
                    }`}
                  >
                    {m.role === "assistant" ? <SimpleMarkdown content={m.content} /> : m.content}
                    {m.role === "assistant" && (
                      <div className="mt-2 text-[10px] text-slate-500">Provider: {m.provider_used}</div>
                    )}
                  </div>
                  {m.role === "user" && (
                    <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-blue-600/25 text-blue-300">
                      <UserIcon className="h-4 w-4" />
                    </div>
                  )}
                </div>
              ))}

              {streamingText && (
                <div className="flex gap-3">
                  <div className="flex h-8 w-8 shrink-0 items-center justify-center rounded-lg bg-violet-600/25 text-violet-300">
                    <Bot className="h-4 w-4" />
                  </div>
                  <div className="max-w-[80%] rounded-2xl border border-white/10 bg-slate-950/75 px-4 py-3 text-sm leading-relaxed text-slate-200">
                    <SimpleMarkdown content={streamingText} />
                    <span className="ml-1 inline-block h-3.5 w-1.5 animate-pulse bg-violet-400" />
                  </div>
                </div>
              )}

              {lastAssistant?.suggested_questions?.length ? (
                <div className="flex flex-wrap gap-2 pt-2">
                  {lastAssistant.suggested_questions.map((sq) => (
                    <button
                      key={sq}
                      onClick={() => sendMessage(sq)}
                      className="rounded-full border border-violet-500/30 bg-violet-500/10 px-3 py-1.5 text-xs text-violet-200 hover:bg-violet-500/20"
                    >
                      {sq}
                    </button>
                  ))}
                </div>
              ) : null}
              <div ref={bottomRef} />
            </>
          )}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            sendMessage();
          }}
          className="flex items-center gap-3 border-t border-white/10 bg-slate-950/60 p-4"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask about resume improvements, skill roadmaps, interview prep, or career strategy..."
            className="input-field flex-1"
            disabled={sending}
          />
          <button type="submit" disabled={sending || !input.trim()} className="btn-primary px-5">
            {sending ? <Loader2 className="h-4 w-4 animate-spin" /> : <Send className="h-4 w-4" />}
          </button>
        </form>
      </GlassCard>
    </div>
  );
};
