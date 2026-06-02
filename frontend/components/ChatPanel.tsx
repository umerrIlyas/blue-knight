"use client";

import { useEffect, useRef, useState } from "react";
import type { ChatMessage } from "@/lib/types";
import { Send } from "./icons";

const EXAMPLES = [
  '{"min_revenue": 5}',
  '{"industry": "tech"}',
  '{"countries": ["UK", "FR"]}',
  '{"industry": null}',
];

function roleInitial(role: ChatMessage["role"]) {
  return role === "user" ? "U" : role === "agent" ? "AI" : "i";
}

function Bubble({ m, pending }: { m: ChatMessage; pending?: boolean }) {
  const applied = m.metadata?.applied_criteria_patch;
  return (
    <div className={`msg ${m.role} ${pending ? "pending" : ""}`}>
      <div className="avatar sm">{roleInitial(m.role)}</div>
      <div className="msg-col">
        <div className="bubble">{m.content}</div>
        {m.metadata && "applied_criteria_patch" in m.metadata ? (
          applied ? (
            <span className="chip ok">criteria updated → v{m.metadata.criteria_version_after}</span>
          ) : (
            <span className="chip muted">no criteria change</span>
          )
        ) : null}
      </div>
    </div>
  );
}

export function ChatPanel({
  hasConfig,
  loading,
  messages,
  pendingUser,
  awaitingAgent,
  onSend,
}: {
  hasConfig: boolean;
  loading: boolean;
  messages: ChatMessage[];
  pendingUser: string | null;
  awaitingAgent: boolean;
  onSend: (content: string) => void;
}) {
  const [value, setValue] = useState("");
  const bodyRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bodyRef.current?.scrollTo({ top: bodyRef.current.scrollHeight, behavior: "smooth" });
  }, [messages, pendingUser, awaitingAgent]);

  function submit() {
    const content = value.trim();
    if (!content || awaitingAgent) return;
    onSend(content);
    setValue("");
  }

  return (
    <section className="panel chat">
      <header className="panel-head">
        <h2>Conversation</h2>
      </header>

      <div className="panel-body chat-body" ref={bodyRef}>
        {loading ? (
          <div className="loading-rows">
            <span className="skeleton w60" />
            <span className="skeleton w40 right" />
            <span className="skeleton w70" />
          </div>
        ) : !hasConfig ? (
          <div className="empty">
            <div className="empty-icon">💬</div>
            <p>Open or create a configuration to start chatting.</p>
          </div>
        ) : messages.length === 0 && !pendingUser ? (
          <div className="empty">
            <div className="empty-icon">✨</div>
            <p>No messages yet. Say hello, or send JSON to edit the criteria.</p>
          </div>
        ) : (
          <>
            {messages.map((m) => (
              <Bubble key={m.id} m={m} />
            ))}
            {pendingUser ? (
              <Bubble
                pending
                m={{
                  id: -1,
                  search_configuration_id: 0,
                  role: "user",
                  content: pendingUser,
                  metadata: null,
                  user_id: null,
                  created_at: "",
                }}
              />
            ) : null}
            {awaitingAgent ? (
              <div className="msg agent">
                <div className="avatar sm">AI</div>
                <div className="msg-col">
                  <div className="bubble typing">
                    <span /> <span /> <span />
                  </div>
                </div>
              </div>
            ) : null}
          </>
        )}
      </div>

      {hasConfig ? (
        <div className="composer-wrap">
          <div className="examples">
            <span className="examples-label">try</span>
            {EXAMPLES.map((ex) => (
              <button key={ex} className="example-chip" onClick={() => setValue(ex)}>
                {ex}
              </button>
            ))}
          </div>
          <div className="composer">
            <textarea
              value={value}
              placeholder="Message the agent… (Enter to send, Shift+Enter for newline)"
              onChange={(e) => setValue(e.target.value)}
              onKeyDown={(e) => {
                if (e.key === "Enter" && !e.shiftKey) {
                  e.preventDefault();
                  submit();
                }
              }}
            />
            <button className="send" disabled={awaitingAgent || !value.trim()} onClick={submit}>
              {awaitingAgent ? <span className="spinner" /> : <Send size={17} />}
            </button>
          </div>
        </div>
      ) : null}
    </section>
  );
}
