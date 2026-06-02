"use client";

import type { CriteriaVersion } from "@/lib/types";
import { Eye, Revert } from "./icons";

export function VersionsPanel({
  loading,
  versions,
  viewingVersion,
  revertingVersion,
  onView,
  onRevert,
}: {
  loading: boolean;
  versions: CriteriaVersion[];
  viewingVersion: number | null;
  revertingVersion: number | null;
  onView: (version: number) => void;
  onRevert: (version: number) => void;
}) {
  const current = versions[0]?.version; // newest-first

  return (
    <section className="panel versions">
      <header className="panel-head">
        <h2>History</h2>
        {versions.length > 0 ? <span className="count">{versions.length}</span> : null}
      </header>

      <div className="panel-body">
        {loading ? (
          <div className="loading-rows">
            <span className="skeleton block sm" />
            <span className="skeleton block sm" />
          </div>
        ) : versions.length === 0 ? (
          <div className="empty small">
            <p>No versions yet.</p>
          </div>
        ) : (
          <ol className="timeline">
            {versions.map((v) => {
              const isCurrent = v.version === current;
              return (
                <li
                  key={v.id}
                  className={`tl-item ${v.version === viewingVersion ? "viewing" : ""}`}
                >
                  <span className={`tl-dot ${v.source}`} />
                  <div className="tl-card">
                    <div className="tl-top">
                      <div className="tl-title">
                        <strong>v{v.version}</strong>
                        {isCurrent ? <span className="badge-current">current</span> : null}
                        <span className={`src-chip ${v.source}`}>{v.source}</span>
                      </div>
                      <div className="tl-actions">
                        <button className="icon-btn" title="View" onClick={() => onView(v.version)}>
                          <Eye />
                        </button>
                        {!isCurrent ? (
                          <button
                            className="icon-btn"
                            title={`Revert to v${v.version}`}
                            disabled={revertingVersion !== null}
                            onClick={() => onRevert(v.version)}
                          >
                            {revertingVersion === v.version ? (
                              <span className="spinner sm" />
                            ) : (
                              <Revert />
                            )}
                          </button>
                        ) : null}
                      </div>
                    </div>
                    <div className="tl-meta">
                      {new Date(v.ts).toLocaleString()}
                      {v.caused_by_message_id ? ` · from msg #${v.caused_by_message_id}` : ""}
                    </div>
                  </div>
                </li>
              );
            })}
          </ol>
        )}
      </div>
    </section>
  );
}
