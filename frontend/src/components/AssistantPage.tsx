"use client";

import { useState } from "react";
import { ArrowRight, Bot, Send } from "lucide-react";
import { api } from "@/lib/api";
import type { PageKey } from "./Sidebar";

interface ChatTurn {
  role: "user" | "assistant";
  text: string;
  suggestedPage?: string | null;
  provider?: string;
}

export function AssistantPage({
  selectedLanguages,
  onNavigate,
}: {
  selectedLanguages: string[];
  onNavigate: (page: PageKey) => void;
}) {
  const [input, setInput] = useState("");
  const [busy, setBusy] = useState(false);
  const [messages, setMessages] = useState<ChatTurn[]>([
    {
      role: "assistant",
      text: "Hello! I am your TubePilot AI Copilot. Ask me about your Drive library, re-edit opportunities, Bengali/Hindi/English SEO, thumbnails, or YouTube publishing readiness.",
    },
  ]);

  const send = async (promptText?: string) => {
    const msg = (promptText ?? input).trim();
    if (!msg || busy) return;
    setMessages((prev) => [...prev, { role: "user", text: msg }]);
    if (!promptText) setInput("");
    setBusy(true);
    try {
      const res = await api.assistantChat(msg, selectedLanguages);
      setMessages((prev) => [
        ...prev,
        {
          role: "assistant",
          text: res.reply,
          suggestedPage: res.suggested_page,
          provider: res.provider,
        },
      ]);
    } catch (err) {
      setMessages((prev) => [
        ...prev,
        { role: "assistant", text: `Error: ${err instanceof Error ? err.message : String(err)}` },
      ]);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="space-y-5">
      <div>
        <h2 className="text-2xl font-bold text-white">TubePilot AI Assistant</h2>
        <p className="mt-1 text-sm text-slate-400">
          Context-aware channel strategist grounded in your real library, analyses, branding, and upload queue.
        </p>
      </div>

      <div className="flex flex-wrap gap-2">
        {[
          "What videos are ready to edit or publish?",
          "Recommend a Bengali + English SEO strategy",
          "How should I generate my channel logo and thumbnails?",
          "Check my automation and upload status",
        ].map((chip) => (
          <button
            key={chip}
            onClick={() => send(chip)}
            className="glass-card rounded-full px-3 py-1.5 text-xs text-cyan-200 hover:border-cyan-400/50"
          >
            {chip}
          </button>
        ))}
      </div>

      <div className="glass-panel flex h-[480px] flex-col rounded-2xl p-4">
        <div className="flex-1 space-y-3 overflow-y-auto pr-1">
          {messages.map((m, idx) => (
            <div
              key={idx}
              className={`max-w-2xl rounded-2xl p-3.5 text-xs leading-relaxed ${
                m.role === "user"
                  ? "ml-auto bg-gradient-to-r from-cyan-500/20 to-violet-500/20 text-white"
                  : "glass-card text-slate-200"
              }`}
            >
              <div className="mb-1 flex items-center gap-1.5 text-[10px] font-semibold uppercase text-cyan-300">
                {m.role === "assistant" && <Bot className="h-3.5 w-3.5" />}
                <span>{m.role}</span>
                {m.provider && <span className="text-slate-500">• {m.provider}</span>}
              </div>
              <p>{m.text}</p>
              {m.suggestedPage && (
                <button
                  onClick={() => onNavigate(m.suggestedPage as PageKey)}
                  className="mt-2 inline-flex items-center gap-1 rounded-lg bg-cyan-500/20 px-2.5 py-1 text-[11px] font-semibold text-cyan-300 hover:bg-cyan-500/30"
                >
                  Open {m.suggestedPage} <ArrowRight className="h-3 w-3" />
                </button>
              )}
            </div>
          ))}
        </div>

        <form
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
          className="mt-3 flex gap-2 border-t border-white/10 pt-3"
        >
          <input
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Ask TubePilot AI anything about your channel workflow..."
            className="flex-1 rounded-xl border border-white/15 bg-slate-950/70 px-3.5 py-2.5 text-xs text-white"
          />
          <button
            type="submit"
            disabled={busy || !input.trim()}
            className="neon-gradient-btn inline-flex items-center gap-1.5 rounded-xl px-4 py-2 text-xs font-bold disabled:opacity-50"
          >
            <Send className="h-3.5 w-3.5" /> Send
          </button>
        </form>
      </div>
    </div>
  );
}
