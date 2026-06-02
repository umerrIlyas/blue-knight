"use client";

import type { Criteria, CriteriaVersion } from "@/lib/types";
import { ArrowLeft } from "./icons";

function DiffList({ diff }: { diff: Record<string, unknown> }) {
  const entries = Object.entries(diff);
  if (entries.length === 0) return null;
  return (
    <div className="difflist">
      {entries.map(([k, v]) => (
        <div key={k} className={`diff-row ${v === null ? "removed" : "set"}`}>
          <span className="diff-sign">{v === null ? "−" : "+"}</span>
          <span className="diff-key">{k}</span>
          {v === null ? (
            <span className="diff-note">removed</span>
          ) : (
            <span className="diff-val">{JSON.stringify(v)}</span>
          )}
        </div>
      ))}
    </div>
  );
}

export function CriteriaPanel({
  loading,
  criteria,
  etag,
  viewing,
  onBackToCurrent,
}: {
  loading: boolean;
  criteria: Criteria | null;
  etag: string | null;
  viewing: CriteriaVersion | null;
  onBackToCurrent: () => void;
}) {
  const content = viewing ? viewing.content : (criteria?.content ?? {});
  const versionLabel = viewing ? `v${viewing.version}` : criteria ? `v${criteria.version}` : "—";

  return (
    <section className="panel criteria">
      <header className="panel-head">
        <h2>Criteria</h2>
        <div className="head-right">
          {viewing ? (
            <span className={`src-chip ${viewing.source}`}>{viewing.source}</span>
          ) : etag ? (
            <span className="etag" title="ETag header">
              ETag {etag}
            </span>
          ) : null}
          <span className="version-tag">{versionLabel}</span>
        </div>
      </header>

      {viewing ? (
        <div className="view-banner">
          <span>
            Viewing <strong>v{viewing.version}</strong> (read-only)
          </span>
          <button className="link" onClick={onBackToCurrent}>
            <ArrowLeft size={13} /> Back to current
          </button>
        </div>
      ) : null}

      <div className="panel-body">
        {loading ? (
          <div className="skeleton block" />
        ) : !criteria && !viewing ? (
          <div className="empty small">
            <p>Open a configuration to see its criteria.</p>
          </div>
        ) : (
          <>
            <pre className="code">{JSON.stringify(content, null, 2)}</pre>
            {viewing?.diff && Object.keys(viewing.diff).length > 0 ? (
              <>
                <div className="sub-label">Changes in this version</div>
                <DiffList diff={viewing.diff} />
              </>
            ) : null}
            {viewing && viewing.source === "manual_revert" ? (
              <p className="note">Reverted snapshot — content copied forward from an earlier version.</p>
            ) : null}
          </>
        )}
      </div>
    </section>
  );
}
