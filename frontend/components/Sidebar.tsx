"use client";

import { useState } from "react";
import type { SavedConfig } from "@/lib/storage";
import type { TokenIdentity } from "@/lib/jwt";
import { Plus, Trash } from "./icons";

export function Sidebar({
  identity,
  tokenSet,
  configs,
  activeId,
  busyNew,
  onConnect,
  onSignOut,
  onNewConfig,
  onOpen,
  onRemove,
}: {
  identity: TokenIdentity | null;
  tokenSet: boolean;
  configs: SavedConfig[];
  activeId: number | null;
  busyNew: boolean;
  onConnect: (token: string) => void;
  onSignOut: () => void;
  onNewConfig: () => void;
  onOpen: (id: number) => void;
  onRemove: (id: number) => void;
}) {
  const [tokenInput, setTokenInput] = useState("");
  const [openId, setOpenId] = useState("");

  return (
    <aside className="sidebar">
      <section className="side-block">
        <div className="side-label">Account</div>
        {tokenSet && identity ? (
          <div className="identity">
            <div className="avatar">{identity.userId}</div>
            <div className="identity-meta">
              <strong>user {identity.userId}</strong>
              <span>org {identity.orgId}</span>
            </div>
            <button className="link" onClick={onSignOut} title="Forget token">
              Sign out
            </button>
          </div>
        ) : (
          <div className="connect">
            <input
              type="password"
              value={tokenInput}
              placeholder="Paste bearer token"
              onChange={(e) => setTokenInput(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && onConnect(tokenInput.trim())}
            />
            <button onClick={() => onConnect(tokenInput.trim())}>Connect</button>
            <p className="hint">
              Get one from <code>python -m scripts.seed</code>.
            </p>
          </div>
        )}
      </section>

      <section className="side-block grow">
        <div className="side-label row">
          <span>Configurations</span>
          <button className="ghost sm" disabled={!tokenSet || busyNew} onClick={onNewConfig}>
            {busyNew ? <span className="spinner sm" /> : <Plus size={14} />}
            New
          </button>
        </div>

        <div className="config-list">
          {configs.length === 0 ? (
            <div className="side-empty">
              {tokenSet ? "No configurations yet." : "Connect to get started."}
            </div>
          ) : (
            configs.map((c) => (
              <div
                key={c.id}
                className={`config-item ${c.id === activeId ? "active" : ""}`}
                onClick={() => onOpen(c.id)}
              >
                <div className="config-main">
                  <strong>Config #{c.id}</strong>
                  <span>
                    org {c.orgId} · {new Date(c.createdAt).toLocaleDateString()}
                  </span>
                </div>
                <button
                  className="icon-btn danger"
                  title="Remove bookmark"
                  onClick={(e) => {
                    e.stopPropagation();
                    onRemove(c.id);
                  }}
                >
                  <Trash size={13} />
                </button>
              </div>
            ))
          )}
        </div>

        <div className="open-by-id">
          <input
            value={openId}
            placeholder="Open by id…"
            onChange={(e) => setOpenId(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Enter" && openId) {
                onOpen(parseInt(openId, 10));
                setOpenId("");
              }
            }}
          />
        </div>
      </section>
    </aside>
  );
}
