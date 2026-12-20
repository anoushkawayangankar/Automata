"use client";
import { useCallback, useEffect, useState } from "react";

type Configuration = {
  seed: number;
  departments: number;
  employees: number;
  suppliers: number;
  customers: number;
  products: number;
  purchase_orders: number;
  anomaly_frequency: number;
  workflow_delay_hours: number;
  start_date: string;
  end_date: string;
};
type Run = {
  id: string;
  status: string;
  progress: number;
  error: string | null;
  summary: { counts?: Record<string, number>; generation_seconds?: number };
};
type Row = Record<string, unknown>;
const initial: Configuration = {
  seed: 42,
  departments: 6,
  employees: 100,
  suppliers: 50,
  customers: 200,
  products: 500,
  purchase_orders: 5000,
  anomaly_frequency: 0.08,
  workflow_delay_hours: 24,
  start_date: "2025-01-01",
  end_date: "2025-12-31",
};
const resources = [
  "business-events",
  "purchase-orders",
  "invoices",
  "inventory",
];
const api = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";
export default function Simulation() {
  const [config, setConfig] = useState(initial);
  const [key, setKey] = useState("");
  const [run, setRun] = useState<Run | null>(null);
  const [runId, setRunId] = useState("");
  const [resource, setResource] = useState("business-events");
  const [rows, setRows] = useState<Row[]>([]);
  const [offset, setOffset] = useState(0);
  const [total, setTotal] = useState(0);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [activity, setActivity] = useState("");
  const request = useCallback(
    async (path: string, options: RequestInit = {}) => {
      const response = await fetch(`${api}/api/v1/simulation${path}`, {
        ...options,
        headers: {
          Authorization: `Bearer ${key}`,
          "Content-Type": "application/json",
        },
        signal: AbortSignal.timeout(30000),
      });
      if (!response.ok)
        throw new Error(
          `${response.status}: ${JSON.stringify((await response.json()).detail)}`,
        );
      return response;
    },
    [key],
  );
  useEffect(() => {
    if (!run || ["completed", "failed"].includes(run.status)) return;
    let active = true;
    const timer = setInterval(async () => {
      try {
        const next: Run = await (await request(`/runs/${run.id}`)).json();
        if (active) setRun(next);
      } catch (e) {
        if (active) setError(String(e));
      }
    }, 1500);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [run, request]);
  useEffect(() => {
    if (run?.status !== "completed") return;
    let active = true;
    void request(
      `/runs/${run.id}/records/${resource}?limit=20&offset=${offset}${resource === "business-events" && activity ? `&activity=${encodeURIComponent(activity)}` : ""}`,
    )
      .then((r) => r.json())
      .then((page) => {
        if (active) {
          setRows(page.items);
          setTotal(page.total);
        }
      })
      .catch((e) => {
        if (active) setError(String(e));
      });
    return () => {
      active = false;
    };
  }, [run, resource, offset, activity, request]);
  async function generate() {
    setError("");
    setBusy(true);
    try {
      const next: Run = await (
        await request("/runs", { method: "POST", body: JSON.stringify(config) })
      ).json();
      setRun(next);
      setRunId(next.id);
      setRows([]);
      setOffset(0);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function load() {
    setError("");
    try {
      setRun(
        await (await request(`/runs/${encodeURIComponent(runId)}`)).json(),
      );
      setOffset(0);
    } catch (e) {
      setError(String(e));
    }
  }
  async function download(format: string) {
    if (!run) return;
    try {
      const response = await request(
        `/runs/${run.id}/events/export?format=${format}`,
      );
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = `events-${run.id}.${format}`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(String(e));
    }
  }
  const input =
    "mt-1 w-full rounded-md border border-slate-300 bg-white px-3 py-2 text-sm";
  return (
    <div className="mt-8 space-y-6">
      <section className="rounded-xl border border-slate-200 bg-white p-6">
        <h2 className="text-xl font-semibold">Internal simulated ERP</h2>
        <p className="mt-2 text-sm text-slate-500">
          Fictional manufacturing records. Development access only. Your API key
          stays in memory and is sent only to the configured backend.
        </p>
        <label className="mt-5 block text-sm">
          Development API key
          <input
            type="password"
            autoComplete="off"
            value={key}
            onChange={(e) => setKey(e.target.value)}
            className={input}
          />
        </label>
        <form
          onSubmit={(e) => {
            e.preventDefault();
            void generate();
          }}
        >
          <div className="mt-5 grid gap-4 sm:grid-cols-3">
            {Object.entries(config).map(([name, value]) => (
              <label key={name} className="text-sm capitalize">
                {name.replaceAll("_", " ")}
                <input
                  required
                  className={input}
                  type={name.endsWith("date") ? "date" : "number"}
                  step={name === "anomaly_frequency" ? "0.01" : "1"}
                  min={name === "anomaly_frequency" || name === "seed" ? 0 : 1}
                  max={name === "anomaly_frequency" ? 0.5 : undefined}
                  value={value}
                  onChange={(e) =>
                    setConfig({
                      ...config,
                      [name]: name.endsWith("date")
                        ? e.target.value
                        : Number(e.target.value),
                    })
                  }
                />
              </label>
            ))}
          </div>
          <div className="mt-5 flex flex-wrap gap-3">
            <button
              disabled={
                busy ||
                !key ||
                (!!run && ["pending", "running"].includes(run.status))
              }
              className="rounded-md bg-teal-800 px-4 py-2 text-white disabled:opacity-40"
            >
              {busy ? "Submitting…" : "Generate dataset"}
            </button>
            <button
              type="button"
              onClick={() =>
                setConfig({
                  ...initial,
                  departments: 3,
                  employees: 9,
                  suppliers: 4,
                  customers: 8,
                  products: 10,
                  purchase_orders: 40,
                })
              }
              className="rounded-md border px-4 py-2"
            >
              Use small profile
            </button>
          </div>
        </form>
        <div className="mt-6 flex gap-3">
          <input
            aria-label="Existing simulation run ID"
            placeholder="Existing simulation run ID"
            className={input}
            value={runId}
            onChange={(e) => setRunId(e.target.value)}
          />
          <button
            onClick={() => void load()}
            disabled={!key || !runId}
            className="shrink-0 rounded-md border px-4"
          >
            Load run
          </button>
        </div>
      </section>
      {error && (
        <p role="alert" className="rounded-lg bg-red-50 p-4 text-red-800">
          {error}
        </p>
      )}
      {run && (
        <section className="rounded-xl border border-slate-200 bg-white p-6">
          <p role="status">
            Run {run.id}: <strong>{run.status}</strong> · {run.progress}%
          </p>
          <progress className="mt-3 w-full" max={100} value={run.progress} />
          {run.error && <p className="text-red-700">{run.error}</p>}
          <div className="mt-4 grid grid-cols-2 gap-3 md:grid-cols-4">
            {Object.entries(run.summary.counts ?? {})
              .filter(([name]) => name !== "anomaly_labels")
              .map(([name, count]) => (
                <div key={name} className="rounded-lg bg-slate-50 p-3">
                  <p className="text-xs text-slate-500">
                    {name.replaceAll("_", " ")}
                  </p>
                  <p className="mt-1 text-xl font-semibold">
                    {count.toLocaleString()}
                  </p>
                </div>
              ))}
          </div>
          {run.status === "completed" && (
            <>
              <div className="mt-5 flex flex-wrap gap-3">
                {["csv", "json"].map((format) => (
                  <button
                    key={format}
                    onClick={() => void download(format)}
                    className="rounded-md border px-4 py-2"
                  >
                    Export events · {format.toUpperCase()}
                  </button>
                ))}
              </div>
              <div className="mt-6 flex flex-wrap gap-3">
                {resources.map((name) => (
                  <button
                    key={name}
                    onClick={() => {
                      setResource(name);
                      setOffset(0);
                      setRows([]);
                    }}
                    className={`rounded-md px-3 py-2 text-sm ${resource === name ? "bg-teal-800 text-white" : "bg-slate-100"}`}
                  >
                    {name.replaceAll("-", " ")}
                  </button>
                ))}
              </div>
              {resource === "business-events" && (
                <label className="mt-4 block text-sm">
                  Exact activity filter
                  <input
                    className={input}
                    value={activity}
                    onChange={(e) => {
                      setActivity(e.target.value);
                      setOffset(0);
                    }}
                  />
                </label>
              )}
              <div className="mt-4 overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr>
                      {Object.keys(rows[0] ?? {})
                        .filter(
                          (k) =>
                            ![
                              "organization_id",
                              "simulation_run_id",
                              "event_metadata",
                            ].includes(k),
                        )
                        .map((k) => (
                          <th
                            key={k}
                            className="whitespace-nowrap border-b p-3"
                          >
                            {k.replaceAll("_", " ")}
                          </th>
                        ))}
                    </tr>
                  </thead>
                  <tbody>
                    {rows.map((row) => (
                      <tr key={String(row.id)}>
                        {Object.entries(row)
                          .filter(
                            ([k]) =>
                              ![
                                "organization_id",
                                "simulation_run_id",
                                "event_metadata",
                              ].includes(k),
                          )
                          .map(([k, v]) => (
                            <td
                              key={k}
                              className="whitespace-nowrap border-b p-3"
                            >
                              {String(v ?? "")}
                            </td>
                          ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
                {!rows.length && (
                  <p className="p-5 text-sm text-slate-500">
                    No matching records.
                  </p>
                )}
              </div>
              <div className="mt-4 flex items-center gap-4 text-sm">
                <button
                  disabled={offset === 0}
                  onClick={() => setOffset(Math.max(0, offset - 20))}
                >
                  Previous
                </button>
                <span>
                  {offset + 1}–{Math.min(offset + 20, total)} of {total}
                </span>
                <button
                  disabled={offset + 20 >= total}
                  onClick={() => setOffset(offset + 20)}
                >
                  Next
                </button>
              </div>
            </>
          )}
        </section>
      )}
    </div>
  );
}
