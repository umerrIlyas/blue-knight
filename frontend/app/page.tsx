"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { ChatPanel } from "@/components/ChatPanel";
import { CriteriaPanel } from "@/components/CriteriaPanel";
import { Sidebar } from "@/components/Sidebar";
import { ToastStack, type ToastItem } from "@/components/Toast";
import { VersionsPanel } from "@/components/VersionsPanel";
import { Knight } from "@/components/icons";
import { ApiError, api } from "@/lib/api";
import { decodeToken, type TokenIdentity } from "@/lib/jwt";
import {
  loadConfigs,
  removeConfig as removeStored,
  saveConfig,
  tokenStore,
  type SavedConfig,
} from "@/lib/storage";
import type { ChatMessage, Criteria, CriteriaVersion } from "@/lib/types";

export default function Home() {
  const [token, setToken] = useState("");
  const [identity, setIdentity] = useState<TokenIdentity | null>(null);
  const [configs, setConfigs] = useState<SavedConfig[]>([]);
  const [configId, setConfigId] = useState<number | null>(null);

  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [criteria, setCriteria] = useState<Criteria | null>(null);
  const [etag, setEtag] = useState<string | null>(null);
  const [versions, setVersions] = useState<CriteriaVersion[]>([]);
  const [viewing, setViewing] = useState<CriteriaVersion | null>(null);

  const [loadingPanels, setLoadingPanels] = useState(false);
  const [busyNew, setBusyNew] = useState(false);
  const [pendingUser, setPendingUser] = useState<string | null>(null);
  const [awaitingAgent, setAwaitingAgent] = useState(false);
  const [revertingVersion, setRevertingVersion] = useState<number | null>(null);

  const [toasts, setToasts] = useState<ToastItem[]>([]);
  const toastId = useRef(0);

  useEffect(() => {
    const saved = tokenStore.get();
    setToken(saved);
    setIdentity(saved ? decodeToken(saved) : null);
    setConfigs(loadConfigs());
  }, []);

  const dismiss = useCallback((id: number) => {
    setToasts((t) => t.filter((x) => x.id !== id));
  }, []);

  const notify = useCallback(
    (message: string, kind: ToastItem["kind"] = "error") => {
      const id = ++toastId.current;
      setToasts((t) => [...t, { id, message, kind }]);
      setTimeout(() => dismiss(id), 4500);
    },
    [dismiss],
  );

  const handle = useCallback(
    (e: unknown) =>
      notify(e instanceof ApiError ? `${e.status} ${e.code}: ${e.message}` : String(e)),
    [notify],
  );

  const refresh = useCallback(
    async (id: number, tok: string, withSpinner = false) => {
      if (withSpinner) setLoadingPanels(true);
      try {
        const [chat, crit, vers] = await Promise.all([
          api.listChat(tok, id),
          api.getCriteria(tok, id),
          api.listVersions(tok, id),
        ]);
        setMessages(chat.data.messages);
        setCriteria(crit.data);
        setEtag(crit.etag);
        setVersions(vers.data);
        setViewing(null);
      } catch (e) {
        handle(e);
      } finally {
        if (withSpinner) setLoadingPanels(false);
      }
    },
    [handle],
  );

  function connect(t: string) {
    if (!t) return notify("Paste a token first.");
    const id = decodeToken(t);
    if (!id) return notify("That doesn't look like a valid token.");
    setToken(t);
    setIdentity(id);
    tokenStore.set(t);
    notify(`Connected as user ${id.userId} (org ${id.orgId}).`, "ok");
  }

  function signOut() {
    setToken("");
    setIdentity(null);
    tokenStore.set("");
    setConfigId(null);
    setMessages([]);
    setCriteria(null);
    setVersions([]);
    notify("Signed out.", "info");
  }

  async function newConfig() {
    if (!token) return notify("Connect first.");
    setBusyNew(true);
    try {
      const { data } = await api.createConfig(token);
      setConfigs(saveConfig({ id: data.id, orgId: data.org_id, createdAt: data.created_at }));
      notify(`Created config #${data.id}.`, "ok");
      openConfig(data.id);
    } catch (e) {
      handle(e);
    } finally {
      setBusyNew(false);
    }
  }

  function openConfig(id: number) {
    if (!id || Number.isNaN(id)) return notify("Enter a valid config id.");
    if (!token) return notify("Connect first.");
    setConfigId(id);
    setMessages([]);
    setCriteria(null);
    setVersions([]);
    refresh(id, token, true);
  }

  function removeConfig(id: number) {
    setConfigs(removeStored(id));
    if (id === configId) {
      setConfigId(null);
      setMessages([]);
      setCriteria(null);
      setVersions([]);
    }
  }

  async function send(content: string) {
    if (!configId) return;
    setPendingUser(content);
    setAwaitingAgent(true);
    try {
      const { data } = await api.sendMessage(token, configId, content);
      await refresh(configId, token);
      if (data.criteria_version_after) {
        notify(`Criteria updated → v${data.criteria_version_after.version}.`, "ok");
      }
    } catch (e) {
      handle(e);
    } finally {
      setPendingUser(null);
      setAwaitingAgent(false);
    }
  }

  async function view(version: number) {
    if (!configId) return;
    try {
      const { data } = await api.getVersion(token, configId, version);
      setViewing(data);
    } catch (e) {
      handle(e);
    }
  }

  async function revert(version: number) {
    if (!configId) return;
    if (!confirm(`Revert criteria to version ${version}? A new version is appended — history is preserved.`))
      return;
    setRevertingVersion(version);
    try {
      await api.revert(token, configId, version);
      await refresh(configId, token);
      notify(`Reverted to v${version}.`, "ok");
    } catch (e) {
      handle(e);
    } finally {
      setRevertingVersion(null);
    }
  }

  return (
    <div className="app">
      <header className="topbar">
        <div className="brand">
          <Knight size={22} />
          <span>
            Blue<b>Knight</b>
          </span>
          <span className="brand-sub">Agent Chat · Criteria Versioning</span>
        </div>
        <div className="topbar-right">
          {identity ? (
            <span className="identity-chip">
              <span className="status-dot" /> user {identity.userId} · org {identity.orgId}
            </span>
          ) : (
            <span className="identity-chip off">
              <span className="status-dot" /> not connected
            </span>
          )}
        </div>
      </header>

      <div className="layout">
        <Sidebar
          identity={identity}
          tokenSet={!!token}
          configs={configs}
          activeId={configId}
          busyNew={busyNew}
          onConnect={connect}
          onSignOut={signOut}
          onNewConfig={newConfig}
          onOpen={openConfig}
          onRemove={removeConfig}
        />

        <main className="workspace">
          <ChatPanel
            hasConfig={configId !== null}
            loading={loadingPanels}
            messages={messages}
            pendingUser={pendingUser}
            awaitingAgent={awaitingAgent}
            onSend={send}
          />
          <div className="rail">
            <CriteriaPanel
              loading={loadingPanels}
              criteria={criteria}
              etag={etag}
              viewing={viewing}
              onBackToCurrent={() => setViewing(null)}
            />
            <VersionsPanel
              loading={loadingPanels}
              versions={versions}
              viewingVersion={viewing?.version ?? null}
              revertingVersion={revertingVersion}
              onView={view}
              onRevert={revert}
            />
          </div>
        </main>
      </div>

      <ToastStack toasts={toasts} onDismiss={dismiss} />
    </div>
  );
}
