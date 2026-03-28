import React, { useEffect, useRef, useState } from "react";
import { createPortal } from "react-dom";

const API_BASE = import.meta.env.VITE_API_BASE || "http://localhost:18000";

/** Human-readable urgency for each priority band (P0 = most urgent … P4 = least urgent). */
const PRIORITY_BAND_LABELS = {
  P0: "most urgent",
  P1: "urgent",
  P2: "high priority",
  P3: "medium priority",
  P4: "least urgent",
};

const FINDINGS_BAND_LEGEND = Object.entries(PRIORITY_BAND_LABELS)
  .map(([k, v]) => `${k} (${v})`)
  .join(" · ");

const CYBER_MAX_FILE_BYTES = 4 * 1024 * 1024;
const CYBER_MAX_FILES = 8;

function guessMimeType(file) {
  if (file.type) return file.type;
  const n = file.name.toLowerCase();
  if (n.endsWith(".jpg") || n.endsWith(".jpeg")) return "image/jpeg";
  if (n.endsWith(".png")) return "image/png";
  if (n.endsWith(".gif")) return "image/gif";
  if (n.endsWith(".webp")) return "image/webp";
  if (n.endsWith(".yaml") || n.endsWith(".yml")) return "application/x-yaml";
  if (n.endsWith(".json")) return "application/json";
  if (n.endsWith(".md")) return "text/markdown";
  if (n.endsWith(".csv")) return "text/csv";
  if (n.endsWith(".xml")) return "application/xml";
  if (n.endsWith(".txt") || n.endsWith(".log")) return "text/plain";
  return "";
}

function readFileAsBase64(file) {
  return new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onload = () => {
      const dataUrl = reader.result;
      const comma = dataUrl.indexOf(",");
      const base64 = comma >= 0 ? dataUrl.slice(comma + 1) : "";
      resolve(base64);
    };
    reader.onerror = () => reject(new Error(`Could not read ${file.name}`));
    reader.readAsDataURL(file);
  });
}

/** Paperclip icon for Cyber AI upload (attachment) */
function FileAttachIcon() {
  return (
    <svg className="cyber-attach-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="none"
        stroke="currentColor"
        strokeWidth="2"
        strokeLinecap="round"
        strokeLinejoin="round"
        d="M21.44 11.05l-9.19 9.19a6 6 0 01-8.49-8.49l9.19-9.19a4 4 0 015.66 5.66l-9.2 9.19a2 2 0 01-2.83-2.83l8.49-8.48"
      />
    </svg>
  );
}

/** Enter full-screen (expand) */
function FullscreenEnterIcon() {
  return (
    <svg className="cyber-fs-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M7 14H5v5h5v-2H7v-3zm-2-4h2V7h3V5H5v5zm12 7h-3v2h5v-5h-2v3zM14 5v2h3v3h2V5h-5z"
      />
    </svg>
  );
}

/** Exit full-screen (restore window) */
function FullscreenExitIcon() {
  return (
    <svg className="cyber-fs-icon" viewBox="0 0 24 24" aria-hidden="true" focusable="false">
      <path
        fill="currentColor"
        d="M5 16h3v3h2v-5H5v2zm3-8H5v2h5V5H8v3zm6 11h2v-3h3v-2h-5v5zm2-11V5h-2v5h5V8h-3z"
      />
    </svg>
  );
}

/** Small robot icon for the Cyber AI launcher button */
function RobotLogo() {
  return (
    <svg className="cyber-launcher-icon" viewBox="0 0 48 48" aria-hidden="true" focusable="false">
      <circle cx="24" cy="7" r="2.5" fill="currentColor" />
      <path d="M24 4v3" stroke="currentColor" strokeWidth="2" strokeLinecap="round" fill="none" />
      <rect x="11" y="12" width="26" height="22" rx="5" fill="currentColor" />
      <circle cx="19" cy="21" r="2.8" fill="#f8fafc" />
      <circle cx="29" cy="21" r="2.8" fill="#f8fafc" />
      <rect x="18" y="28" width="12" height="3" rx="1.5" fill="#f8fafc" opacity="0.9" />
    </svg>
  );
}

export function App() {
  const [findings, setFindings] = useState([]);
  const [error, setError] = useState("");
  const [serviceId, setServiceId] = useState("");
  const [risk, setRisk] = useState(null);
  const [uploadText, setUploadText] = useState("");
  const [uploadMessage, setUploadMessage] = useState("");
  const [isUploading, setIsUploading] = useState(false);
  const [selectedFileName, setSelectedFileName] = useState("");
  const [summary, setSummary] = useState(null);
  const [cbomPlainText, setCbomPlainText] = useState(null);
  const [cyberConfigured, setCyberConfigured] = useState(null);
  const [cyberMessages, setCyberMessages] = useState([]);
  const [cyberInput, setCyberInput] = useState("");
  const [cyberLoading, setCyberLoading] = useState(false);
  const [cyberError, setCyberError] = useState("");
  const [cyberChatOpen, setCyberChatOpen] = useState(false);
  const [cyberFullScreen, setCyberFullScreen] = useState(false);
  const [cyberPendingFiles, setCyberPendingFiles] = useState([]);
  const cyberFileInputRef = useRef(null);

  const downloadPlainTextReport = () => {
    if (!cbomPlainText?.cbom_plain_text?.length) return;
    const content = cbomPlainText.cbom_plain_text.join("\n");
    const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = `cbom-plain-text-service-${serviceId || "report"}.txt`;
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    URL.revokeObjectURL(url);
  };

  const loadFindings = async (sid) => {
    const res = await fetch(`${API_BASE}/findings`);
    if (!res.ok) {
      throw new Error("Could not load findings");
    }
    const data = await res.json();
    const filtered = sid ? data.filter((f) => String(f.service_id) === String(sid)) : [];
    setFindings(filtered);
  };

  useEffect(() => {
    setFindings([]);
  }, []);

  useEffect(() => {
    let cancelled = false;
    (async () => {
      try {
        const res = await fetch(`${API_BASE}/cyber-ai/status`);
        if (!res.ok) return;
        const data = await res.json();
        if (!cancelled) setCyberConfigured(!!data.configured);
      } catch {
        if (!cancelled) setCyberConfigured(false);
      }
    })();
    return () => {
      cancelled = true;
    };
  }, []);

  useEffect(() => {
    if (!cyberChatOpen) return;
    const onKey = (e) => {
      if (e.key !== "Escape") return;
      if (cyberFullScreen) setCyberFullScreen(false);
      else setCyberChatOpen(false);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, [cyberChatOpen, cyberFullScreen]);

  useEffect(() => {
    if (!cyberChatOpen) setCyberFullScreen(false);
  }, [cyberChatOpen]);

  useEffect(() => {
    if (!cyberChatOpen || !cyberFullScreen) {
      document.body.style.overflow = "";
      return;
    }
    document.body.style.overflow = "hidden";
    return () => {
      document.body.style.overflow = "";
    };
  }, [cyberChatOpen, cyberFullScreen]);

  const addCyberFiles = async (event) => {
    const list = event.target.files;
    if (!list?.length) return;
    setCyberError("");
    const next = [...cyberPendingFiles];
    for (const file of list) {
      if (next.length >= CYBER_MAX_FILES) {
        setCyberError(`You can attach at most ${CYBER_MAX_FILES} files.`);
        break;
      }
      if (file.size > CYBER_MAX_FILE_BYTES) {
        setCyberError(`File too large (max 4MB): ${file.name}`);
        continue;
      }
      let mime = guessMimeType(file);
      if (!mime) {
        setCyberError(`Could not detect file type for ${file.name}. Rename with a known extension or use a common format.`);
        continue;
      }
      const isImage = /^image\/(jpeg|png|gif|webp)$/i.test(mime);
      const isText =
        /^(text\/|application\/(json|xml|x-yaml|yaml)$)/i.test(mime) ||
        /\.(txt|md|json|ya?ml|csv|xml|log)$/i.test(file.name);
      if (!isImage && !isText) {
        setCyberError(
          `Unsupported type for ${file.name}. Use photos (JPEG, PNG, GIF, WebP) or text files (txt, md, json, yaml, csv, xml).`
        );
        continue;
      }
      try {
        const data_base64 = await readFileAsBase64(file);
        next.push({
          id: `${Date.now()}-${file.name}-${Math.random().toString(36).slice(2)}`,
          filename: file.name,
          mime_type: mime,
          data_base64,
        });
      } catch (e) {
        setCyberError(e.message || "Could not read file");
      }
    }
    setCyberPendingFiles(next);
    event.target.value = "";
  };

  const removeCyberFile = (id) => {
    setCyberPendingFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const sendCyberMessage = async () => {
    const rawText = cyberInput.trim();
    if ((!rawText && cyberPendingFiles.length === 0) || cyberLoading) return;
    setCyberError("");
    const names = cyberPendingFiles.map((f) => f.filename);
    const displayContent =
      names.length > 0
        ? `${rawText || "(See attached file(s).)"}\n\n[Attached: ${names.join(", ")}]`
        : rawText;
    const messagesForApi = [
      ...cyberMessages.map((m) => ({ role: m.role, content: m.content })),
      { role: "user", content: rawText },
    ];
    const attachments = cyberPendingFiles.map(({ filename, mime_type, data_base64 }) => ({
      filename,
      mime_type,
      data_base64,
    }));
    const pendingSnapshot = [...cyberPendingFiles];
    setCyberMessages((prev) => [...prev, { role: "user", content: displayContent }]);
    setCyberInput("");
    setCyberPendingFiles([]);
    setCyberLoading(true);
    try {
      const res = await fetch(`${API_BASE}/cyber-ai/chat`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ messages: messagesForApi, attachments }),
      });
      const data = await res.json().catch(() => ({}));
      if (!res.ok) {
        const detail = data.detail;
        const msg =
          typeof detail === "string"
            ? detail
            : Array.isArray(detail)
              ? detail.map((d) => d.msg || d).join(" ")
              : "Cyber AI request failed";
        throw new Error(msg);
      }
      setCyberMessages((prev) => [...prev, { role: "assistant", content: data.reply }]);
    } catch (e) {
      setCyberError(e.message || "Cyber AI request failed");
      setCyberMessages((prev) => prev.slice(0, -1));
      setCyberInput(rawText);
      setCyberPendingFiles(pendingSnapshot);
    } finally {
      setCyberLoading(false);
    }
  };

  const loadRisk = async () => {
    setError("");
    try {
      const res = await fetch(`${API_BASE}/services/${serviceId}/risk`);
      if (!res.ok) {
        throw new Error("Service risk not found");
      }
      setRisk(await res.json());
      const summaryRes = await fetch(`${API_BASE}/services/${serviceId}/summary`);
      if (summaryRes.ok) {
        setSummary(await summaryRes.json());
      } else {
        setSummary(null);
      }
      const cbomPlainRes = await fetch(`${API_BASE}/services/${serviceId}/cbom/plain`);
      if (cbomPlainRes.ok) {
        setCbomPlainText(await cbomPlainRes.json());
      } else {
        setCbomPlainText(null);
      }
      await loadFindings(serviceId);
    } catch (e) {
      setError(e.message);
      setRisk(null);
    }
  };

  const uploadCbom = async () => {
    setError("");
    setUploadMessage("");
    setIsUploading(true);
    try {
      const trimmed = uploadText.trim();
      if (!trimmed) {
        throw new Error("Paste a CBOM JSON/YAML first.");
      }

      let format = "yaml";
      let cbom = trimmed;
      if (trimmed.startsWith("{") || trimmed.startsWith("[")) {
        format = "json";
        cbom = JSON.parse(trimmed);
      }

      const res = await fetch(`${API_BASE}/cbom/upload`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format, cbom }),
      });
      if (!res.ok) {
        throw new Error("Upload failed");
      }
      const result = await res.json();
      setServiceId(result.service_id);
      setUploadMessage(`Uploaded ${result.service_name}. Findings created: ${result.findings_created}`);
      await loadFindings(result.service_id);
      const riskRes = await fetch(`${API_BASE}/services/${result.service_id}/risk`);
      if (riskRes.ok) {
        setRisk(await riskRes.json());
      }
      const summaryRes = await fetch(`${API_BASE}/services/${result.service_id}/summary`);
      if (summaryRes.ok) {
        setSummary(await summaryRes.json());
      } else {
        setSummary(null);
      }
      const cbomPlainRes = await fetch(`${API_BASE}/services/${result.service_id}/cbom/plain`);
      if (cbomPlainRes.ok) {
        setCbomPlainText(await cbomPlainRes.json());
      } else {
        setCbomPlainText(null);
      }
    } catch (e) {
      const msg = e?.message || "Upload failed";
      if (msg.includes("Unexpected end of JSON input")) {
        setError("Incomplete JSON. Please paste the full CBOM document.");
      } else if (msg.includes("Unexpected token")) {
        setError("Invalid JSON format. If this is YAML, paste it as plain text and try again.");
      } else {
        setError(msg);
      }
    } finally {
      setIsUploading(false);
    }
  };

  const uploadCbomFile = async (event) => {
    const file = event.target.files?.[0];
    if (!file) return;

    setError("");
    setUploadMessage("");
    setIsUploading(true);
    setSelectedFileName(file.name);

    try {
      const raw = await file.text();
      const lowered = file.name.toLowerCase();
      const format = lowered.endsWith(".yaml") || lowered.endsWith(".yml") ? "yaml" : "json";

      const res = await fetch(`${API_BASE}/cbom/upload`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ format, cbom: raw }),
      });
      if (!res.ok) {
        throw new Error("File upload failed");
      }
      const result = await res.json();
      setServiceId(result.service_id);
      setUploadMessage(
        `Uploaded ${file.name} for ${result.service_name}. Findings created: ${result.findings_created}`
      );
      await loadFindings(result.service_id);
      const riskRes = await fetch(`${API_BASE}/services/${result.service_id}/risk`);
      if (riskRes.ok) {
        setRisk(await riskRes.json());
      }
      const summaryRes = await fetch(`${API_BASE}/services/${result.service_id}/summary`);
      if (summaryRes.ok) {
        setSummary(await summaryRes.json());
      } else {
        setSummary(null);
      }
      const cbomPlainRes = await fetch(`${API_BASE}/services/${result.service_id}/cbom/plain`);
      if (cbomPlainRes.ok) {
        setCbomPlainText(await cbomPlainRes.json());
      } else {
        setCbomPlainText(null);
      }
    } catch (e) {
      setError(e.message);
    } finally {
      setIsUploading(false);
      event.target.value = "";
    }
  };

  return (
    <>
    <main className="page-shell">
      <div className="app-card">
        <header className="app-header">
          <h1>CBOM Crypto Risk Dashboard</h1>
          <p className="subtitle">Analyze uploaded CBOM files with deterministic crypto risk controls.</p>
        </header>

        <section className="panel">
          <h2>Upload CBOM</h2>
          <p className="section-text">
            Upload your CBOM file from your computer, or paste your own CBOM text. No sample data is preloaded.
          </p>
          <div className="row">
            <label className="file-input-label">
              <span className="btn-secondary">Choose File</span>
              <input
                type="file"
                accept=".json,.yaml,.yml,application/json,text/yaml,application/x-yaml"
                onChange={uploadCbomFile}
                disabled={isUploading}
                className="file-input"
              />
            </label>
          </div>
          {selectedFileName && <p className="muted">Selected file: {selectedFileName}</p>}
          <textarea
            className="cbom-input"
            placeholder="Paste your CBOM JSON or YAML here..."
            value={uploadText}
            onChange={(e) => setUploadText(e.target.value)}
          />
          <div className="row">
            <button className="btn-primary" onClick={uploadCbom} disabled={isUploading}>
              {isUploading ? "Uploading..." : "Upload CBOM"}
            </button>
          </div>
          {uploadMessage && <p className="success">{uploadMessage}</p>}
        </section>

        <section className="panel">
          <h2>Service Risk</h2>
          <div className="row">
            <input className="service-input" type="number" value={serviceId} onChange={(e) => setServiceId(e.target.value)} />
            <button className="btn-secondary" onClick={loadRisk}>Load Risk</button>
          </div>
          {risk && <pre className="result-block">{JSON.stringify(risk, null, 2)}</pre>}
        </section>

        <section className="panel">
          <h2>Ingestion Summary</h2>
          {!summary && <p className="section-text">Upload a CBOM or load a service ID to view what was parsed.</p>}
          {summary && <pre className="result-block">{JSON.stringify(summary, null, 2)}</pre>}
        </section>

        <section className="panel">
          <h2>Entire CBOM in Plain Text</h2>
          {!cbomPlainText && <p className="section-text">Upload a CBOM to view the complete file in plain human language.</p>}
          {cbomPlainText && (
            <div>
              <div className="row">
                <button className="btn-secondary" onClick={downloadPlainTextReport}>Download .txt Report</button>
              </div>
              <pre className="result-block">{cbomPlainText.cbom_plain_text.join("\n")}</pre>
            </div>
          )}
        </section>

        <section className="panel">
          <h2>Findings</h2>
          <p className="findings-band-legend">{FINDINGS_BAND_LEGEND}</p>
          {findings.length === 0 && <p className="section-text">No findings for the selected/uploaded service yet.</p>}
          {findings.map((f) => {
            const bandKey = String(f.priority_band ?? "").trim().toUpperCase();
            const bandHint = PRIORITY_BAND_LABELS[bandKey];
            return (
              <article key={f.finding_id} className="card">
                <div className="finding-title">
                  {f.severity} - {f.priority_band}
                  {bandHint != null && (
                    <span className="priority-band-hint"> ({bandHint})</span>
                  )}
                </div>
                <div className="finding-policy">{f.policy_reference}</div>
                <div className="human-title">Evidence</div>
                <pre className="evidence">{JSON.stringify(f.evidence, null, 2)}</pre>
                <div className="human-action"><strong>What to do:</strong> {f.remediation}</div>
              </article>
            );
          })}
        </section>

        {error && <p className="error">{error}</p>}
      </div>
    </main>
    {createPortal(
      <>
        {cyberChatOpen && (
          <div
            className={`cyber-launcher-backdrop ${cyberFullScreen ? "cyber-launcher-backdrop--dim" : ""}`}
            aria-hidden="true"
            onClick={() => {
              if (cyberFullScreen) setCyberFullScreen(false);
              else setCyberChatOpen(false);
            }}
          />
        )}

        <div
          id="cyber-ai-dialog"
          className={`cyber-floating-panel cyber-ai-panel ${cyberChatOpen ? "cyber-floating-panel--open" : ""} ${cyberFullScreen ? "cyber-floating-panel--fullscreen" : ""}`}
          role="dialog"
          aria-modal="true"
          aria-labelledby="cyber-ai-title"
          aria-hidden={!cyberChatOpen}
        >
          <div className="cyber-floating-panel-inner" onClick={(e) => e.stopPropagation()}>
            <div className="cyber-floating-header">
              <h2 id="cyber-ai-title">Cyber AI</h2>
              <div className="cyber-floating-header-actions">
                <button
                  type="button"
                  className="cyber-floating-fs"
                  onClick={() => setCyberFullScreen((v) => !v)}
                  title={cyberFullScreen ? "Exit full screen" : "Full screen"}
                  aria-label={cyberFullScreen ? "Exit full screen" : "Full screen"}
                >
                  {cyberFullScreen ? <FullscreenExitIcon /> : <FullscreenEnterIcon />}
                </button>
                <button
                  type="button"
                  className="cyber-floating-close"
                  onClick={() => {
                    setCyberFullScreen(false);
                    setCyberChatOpen(false);
                  }}
                  aria-label="Close Cyber AI chat"
                >
                  ×
                </button>
              </div>
            </div>
            {cyberConfigured === false && (
              <p className="error cyber-ai-banner">
                Set <code>GROQ_API_KEY</code> for the API service (see README).
              </p>
            )}
            <div className="cyber-chat-log" aria-live="polite">
              {cyberMessages.length === 0 && (
                <p className="section-text muted">Start a conversation below.</p>
              )}
              {cyberMessages.map((m, i) => (
                <div key={i} className={`cyber-msg cyber-msg-${m.role}`}>
                  <span className="cyber-msg-label">{m.role === "user" ? "You" : "Cyber AI"}</span>
                  <div className="cyber-msg-body">{m.content}</div>
                </div>
              ))}
              {cyberLoading && <p className="section-text muted">Thinking…</p>}
            </div>
            <div className="cyber-attach-toolbar">
              <input
                ref={cyberFileInputRef}
                type="file"
                className="file-input"
                multiple
                accept="image/jpeg,image/png,image/gif,image/webp,.txt,.md,.json,.yaml,.yml,.csv,.xml,.log,application/json,text/plain"
                onChange={addCyberFiles}
                disabled={cyberLoading || cyberConfigured === false}
              />
              <button
                type="button"
                className="cyber-attach-icon-btn"
                onClick={() => cyberFileInputRef.current?.click()}
                disabled={cyberLoading || cyberConfigured === false}
                title="Attach photos or files"
                aria-label="Attach photos or files"
              >
                <FileAttachIcon />
              </button>
              {cyberPendingFiles.length > 0 && (
                <ul className="cyber-attach-chips">
                  {cyberPendingFiles.map((f) => (
                    <li key={f.id} className="cyber-attach-chip">
                      <span className="cyber-attach-name">{f.filename}</span>
                      <button
                        type="button"
                        className="cyber-attach-remove"
                        onClick={() => removeCyberFile(f.id)}
                        aria-label={`Remove ${f.filename}`}
                      >
                        ×
                      </button>
                    </li>
                  ))}
                </ul>
              )}
            </div>
            <div className="cyber-chat-input-row">
              <textarea
                className="cyber-chat-input"
                placeholder="Ask about TLS, threats, hardening, tooling… (optional if you only attach files)"
                rows={3}
                value={cyberInput}
                disabled={cyberLoading || cyberConfigured === false}
                onChange={(e) => setCyberInput(e.target.value)}
                onKeyDown={(e) => {
                  if (e.key === "Enter" && !e.shiftKey) {
                    e.preventDefault();
                    sendCyberMessage();
                  }
                }}
              />
              <button
                type="button"
                className="btn-primary"
                onClick={sendCyberMessage}
                disabled={
                  cyberLoading ||
                  cyberConfigured === false ||
                  (!cyberInput.trim() && cyberPendingFiles.length === 0)
                }
              >
                {cyberLoading ? "Sending…" : "Send"}
              </button>
            </div>
            {cyberError && <p className="error">{cyberError}</p>}
          </div>
        </div>

        <button
          type="button"
          className={`cyber-launcher-btn ${cyberChatOpen ? "cyber-launcher-btn--active" : ""} ${cyberFullScreen ? "cyber-launcher-btn--hidden" : ""}`}
          onClick={() => setCyberChatOpen((o) => !o)}
          title={cyberChatOpen ? "Close Cyber AI" : "Open Cyber AI"}
          aria-expanded={cyberChatOpen}
          aria-controls="cyber-ai-dialog"
          id="cyber-ai-launcher"
        >
          <span className="cyber-launcher-glow" aria-hidden="true" />
          <RobotLogo />
          <span className="sr-only">Cyber AI</span>
        </button>
      </>,
      document.body
    )}
  </>
  );
}
