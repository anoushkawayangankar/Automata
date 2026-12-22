"use client";
import { useState, useEffect, useCallback } from "react";
type Row = Record<string, unknown>;
const base =
  (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") +
  "/api/v1/ingestion";
export default function Integrations() {
  const [key, setKey] = useState("");
  const [kind, setKind] = useState("json");
  const [name, setName] = useState("");
  const [run, setRun] = useState("");
  const [mapping, setMapping] = useState("{}");
  const [connector, setConnector] = useState("");
  const [connectors, setConnectors] = useState<Row[]>([]);
  const [jobs, setJobs] = useState<Row[]>([]);
  const [quarantine, setQuarantine] = useState<Row[]>([]);
  const [events, setEvents] = useState<Row[]>([]);
  const [message, setMessage] = useState("");
  const [preview, setPreview] = useState("");
  const [file, setFile] = useState<File | null>(null);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const request = useCallback(
    async (path: string, method = "GET", body?: BodyInit) => {
      const r = await fetch(base + path, {
        method,
        body,
        headers: {
          Authorization: `Bearer ${key}`,
          "Content-Type": "application/json",
        },
        signal: AbortSignal.timeout(30000),
      });
      if (!r.ok) throw new Error(`${r.status}: ${await r.text()}`);
      return r;
    },
    [key],
  );
  const refresh = useCallback(async () => {
    if (!key) return;
    try {
      const [c, j, q, e] = await Promise.all(
        [
          "/connectors",
          "/jobs",
          "/quarantine",
          `/events?limit=20&offset=${offset}`,
        ].map(async (p) => (await request(p)).json()),
      );
      setConnectors(c.items);
      setJobs(j.items);
      setQuarantine(q.items);
      setEvents(e.items);
      setTotal(e.total);
    } catch (e) {
      setMessage(String(e));
    }
  }, [key, offset, request]);
  useEffect(() => {
    if (!key) return;
    const t = setInterval(() => void refresh(), 3000);
    return () => clearInterval(t);
  }, [key, refresh]);
  async function action(path: string, body?: BodyInit) {
    try {
      const r = await request(path, "POST", body);
      const data = await r.json();
      setMessage(JSON.stringify(data.data));
      await refresh();
      return data;
    } catch (e) {
      setMessage(String(e));
    }
  }
  const input = "w-full rounded border p-2 text-sm";
  return (
    <div className="mt-8 space-y-6">
      <section className="rounded-xl border bg-white p-6 space-y-4">
        <h2 className="text-xl font-semibold">Enterprise data ingestion</h2>
        <p className="text-sm text-slate-500">
          Development key stays in memory. No real ERP connection is configured.
          File limit: 10 MiB / 100,000 records; source event IDs required.
        </p>
        <label className="block">
          Development API key
          <input
            className={input}
            type="password"
            value={key}
            onChange={(e) => setKey(e.target.value)}
          />
        </label>
        <button onClick={() => void refresh()} className="rounded border p-2">
          Load connectors and history
        </button>
        <div className="grid gap-3 sm:grid-cols-2">
          <label>
            Connector type
            <select
              className={input}
              value={kind}
              onChange={(e) => setKind(e.target.value)}
            >
              {["simulated", "csv", "json", "webhook"].map((t) => (
                <option key={t}>{t}</option>
              ))}
            </select>
          </label>
          <label>
            Name
            <input
              className={input}
              value={name}
              onChange={(e) => setName(e.target.value)}
            />
          </label>
          <label>
            Simulation run ID
            <input
              className={input}
              value={run}
              onChange={(e) => setRun(e.target.value)}
            />
          </label>
          <label>
            Field mapping (canonical field → source field)
            <textarea
              className={input}
              value={mapping}
              onChange={(e) => setMapping(e.target.value)}
            />
          </label>
        </div>
        <button
          className="rounded bg-teal-800 p-2 text-white"
          onClick={() => {
            try {
              void action(
                "/connectors",
                JSON.stringify({
                  name,
                  kind,
                  run_id: run || null,
                  mapping: JSON.parse(mapping),
                }),
              ).then((d) => {
                if (d) setConnector(d.data.id);
              });
            } catch (e) {
              setMessage(String(e));
            }
          }}
        >
          Create connector
        </button>
        <label className="block">
          Existing connector
          <select
            className={input}
            value={connector}
            onChange={(e) => setConnector(e.target.value)}
          >
            <option value="">Select a connector</option>
            {connectors.map((c) => (
              <option key={String(c.id)} value={String(c.id)}>
                {String(c.name)} · {String(c.kind)} · {String(c.health)}
              </option>
            ))}
          </select>
        </label>
        <div className="flex gap-3">
          <button
            disabled={!connector}
            onClick={() => void action(`/connectors/${connector}/test`)}
          >
            Test connection
          </button>
          <button
            disabled={!connector}
            onClick={() => void action(`/connectors/${connector}/jobs`)}
          >
            Sync simulated source
          </button>
        </div>
        <label className="block">
          CSV / JSON upload
          <input
            type="file"
            accept=".csv,.json"
            onChange={(e) => {
              const f = e.target.files?.[0];
              if (f && f.size <= 10 * 1024 * 1024) {
                setFile(f);
                void f.slice(0, 2000).text().then(setPreview);
              } else setMessage("File exceeds 10 MiB");
            }}
          />
        </label>
        <pre className="overflow-auto text-xs max-h-48">{preview}</pre>
        <button
          disabled={!file || !connector}
          onClick={() => {
            if (file) void action(`/connectors/${connector}/upload`, file);
          }}
        >
          Upload and ingest
        </button>
        <p className="text-sm">
          Webhook clients POST an array to /connectors/{connector || "ID"}
          /webhook with the bearer key, unique X-Delivery-ID and fresh ISO
          X-Delivery-Timestamp (within five minutes).
        </p>
        <label className="block">
          Corrected record array
          <textarea
            className={input}
            id="corrections"
            value={preview.startsWith("[") ? preview : ""}
            onChange={(e) => setPreview(e.target.value)}
          />
        </label>
        <button
          disabled={!connector}
          onClick={() => {
            try {
              void action(
                `/connectors/${connector}/corrections`,
                JSON.stringify({ records: JSON.parse(preview) }),
              );
            } catch (e) {
              setMessage(String(e));
            }
          }}
        >
          Submit corrected records
        </button>
      </section>
      <p role="status" className="break-all text-sm">
        {message}
      </p>
      <section className="rounded-xl border bg-white p-6">
        <h2 className="font-semibold">Ingestion job history</h2>
        {jobs.map((j) => (
          <div key={String(j.id)} className="border-b py-3 text-sm">
            <p>
              {String(j.id)} · {String(j.status)} · {String(j.checkpoint)}/
              {String(j.total)}
            </p>
            <p>
              Accepted {String(j.accepted)} · Rejected {String(j.rejected)} ·
              Duplicates {String(j.duplicates)}
            </p>
            {j.status !== "completed" && (
              <button onClick={() => void action(`/jobs/${j.id}/retry`)}>
                Retry from checkpoint
              </button>
            )}
          </div>
        ))}
      </section>
      <section className="rounded-xl border bg-white p-6">
        <h2 className="font-semibold">Validation errors (first 50)</h2>
        <pre className="overflow-auto max-h-64 text-xs">
          {JSON.stringify(quarantine, null, 2)}
        </pre>
      </section>
      <section className="rounded-xl border bg-white p-6">
        <h2 className="font-semibold">Normalized events · {total}</h2>
        <pre className="overflow-auto max-h-96 text-xs">
          {JSON.stringify(events, null, 2)}
        </pre>
        <button
          disabled={!offset}
          onClick={() => setOffset(Math.max(0, offset - 20))}
        >
          Previous
        </button>{" "}
        ·{" "}
        <button
          disabled={offset + 20 >= total}
          onClick={() => setOffset(offset + 20)}
        >
          Next
        </button>
      </section>
    </div>
  );
}
