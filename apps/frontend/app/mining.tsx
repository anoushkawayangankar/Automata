"use client";
import { useCallback, useEffect, useState } from "react";
import {
  ReactFlow,
  Background,
  Controls,
  MiniMap,
  MarkerType,
  type Node,
  type Edge,
} from "@xyflow/react";
import "@xyflow/react/dist/style.css";
type Row = Record<string, unknown>;
type Run = {
  id: string;
  status: string;
  progress: number;
  error?: string;
  summary?: Row;
  models?: { id: string; version: number }[];
};
const base =
  (process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000") +
  "/api/v1/mining";
function Graph({
  graph,
  petri,
  onInspect,
}: {
  graph: Row;
  petri: boolean;
  onInspect: (row: unknown) => void;
}) {
  const rawNodes = (graph.nodes ?? []) as Row[],
    rawEdges = (graph.edges ?? []) as Row[];
  const nodes: Node[] = rawNodes.map((n, i) => ({
    id: String(n.id),
    data: {
      label: petri ? String(n.label ?? n.id) : `${n.id} · ${n.frequency}`,
    },
    position: { x: (i % 5) * 240, y: Math.floor(i / 5) * 140 },
    style: {
      borderRadius: petri && n.kind === "place" ? 50 : 8,
      background: n.start_cases ? "#d1fae5" : "white",
    },
  }));
  const maximum = Math.max(
    1,
    ...rawEdges.map((e) => Number((e.elapsed_seconds as Row)?.mean ?? 0)),
  );
  const edges: Edge[] = rawEdges.map((e, i) => {
    const mean = Number((e.elapsed_seconds as Row)?.mean ?? 0);
    return {
      id: `edge-${i}`,
      source: String(e.source),
      target: String(e.target),
      label: petri
        ? undefined
        : `${e.frequency} · ${(100 * Number(e.probability)).toFixed(1)}% · ${Math.round(mean / 3600)}h`,
      markerEnd: { type: MarkerType.ArrowClosed },
      style: {
        strokeWidth: petri ? 1 : 1 + Math.log2(Number(e.frequency) + 1),
        stroke: mean > maximum * 0.75 ? "#dc2626" : "#0f766e",
      },
      data: e,
    };
  });
  return (
    <div className="h-[560px] rounded border bg-white">
      <ReactFlow
        defaultNodes={nodes}
        defaultEdges={edges}
        fitView
        onNodeClick={(_, n) =>
          onInspect(rawNodes.find((r) => String(r.id) === n.id))
        }
        onEdgeClick={(_, e) => onInspect(e.data)}
      >
        <Background />
        <Controls />
        <MiniMap />
      </ReactFlow>
    </div>
  );
}
export default function Mining() {
  const [key, setKey] = useState("");
  const [connector, setConnector] = useState("");
  const [department, setDepartment] = useState("");
  const [source, setSource] = useState("");
  const [activity, setActivity] = useState("");
  const [start, setStart] = useState("");
  const [end, setEnd] = useState("");
  const [terminals, setTerminals] = useState("");
  const [noise, setNoise] = useState(0);
  const [frequency, setFrequency] = useState(1);
  const [probability, setProbability] = useState(0);
  const [variantReference, setVariantReference] = useState("");
  const [align, setAlign] = useState(false);
  const [run, setRun] = useState<Run | null>(null);
  const [history, setHistory] = useState<Run[]>([]);
  const [view, setView] = useState("graph");
  const [data, setData] = useState<Row | null>(null);
  const [model, setModel] = useState<Row | null>(null);
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const [inspection, setInspection] = useState<unknown>(null);
  const [offset, setOffset] = useState(0);
  const [reference, setReference] = useState("");
  const [support, setSupport] = useState(0.1);
  const [patternLength, setPatternLength] = useState(4);
  const [weights, setWeights] = useState(
    '{"frequency":1,"repetition":1,"standardization":1,"waiting":1,"exceptions":1,"rework":1}',
  );
  const request = useCallback(
    async (path: string, options: RequestInit = {}) => {
      const response = await fetch(base + path, {
        ...options,
        headers: {
          Authorization: `Bearer ${key}`,
          "Content-Type": "application/json",
        },
        signal: AbortSignal.timeout(30000),
      });
      if (!response.ok)
        throw new Error(`${response.status}: ${await response.text()}`);
      return response;
    },
    [key],
  );
  async function refresh() {
    try {
      const page = await (await request("/analyses")).json();
      setHistory(page.items);
    } catch (e) {
      setError(String(e));
    }
  }
  async function load(id: string) {
    setError("");
    setData(null);
    setModel(null);
    setInspection(null);
    setOffset(0);
    try {
      const next = await (await request(`/analyses/${id}`)).json();
      setRun(next.data);
    } catch (e) {
      setError(String(e));
    }
  }
  useEffect(() => {
    if (!run || ["completed", "failed"].includes(run.status)) return;
    let active = true;
    const timer = setInterval(async () => {
      try {
        const r = await (await request(`/analyses/${run.id}`)).json();
        if (active) setRun(r.data);
      } catch (e) {
        if (active) setError(String(e));
      }
    }, 2000);
    return () => {
      active = false;
      clearInterval(timer);
    };
  }, [run, request]);
  useEffect(() => {
    if (run?.status !== "completed") return;
    let active = true;
    void Promise.all([
      request(
        `/analyses/${run.id}/${view}?limit=30&offset=${offset}&min_frequency=${frequency}&min_probability=${probability}`,
      ).then((r) => r.json()),
      request(`/analyses/${run.id}/model`).then((r) => r.json()),
    ])
      .then(([r, m]) => {
        if (active) {
          setData(r.data);
          setModel(m.data.representation);
        }
      })
      .catch((e) => {
        if (active) setError(String(e));
      });
    return () => {
      active = false;
    };
  }, [run, view, offset, frequency, probability, request]);
  async function discover() {
    setError("");
    setBusy(true);
    try {
      const config = {
        connector_id: connector || null,
        source_system: source || null,
        department_id: department || null,
        activities: activity ? activity.split(",").map((s) => s.trim()) : [],
        start: start ? new Date(start).toISOString() : null,
        end: end ? new Date(end).toISOString() : null,
        terminal_activities: terminals
          ? terminals.split(",").map((s) => s.trim())
          : [],
        noise_threshold: noise,
        alignments: align,
        reference_model_id: reference || null,
        min_support: support,
        max_pattern_length: patternLength,
        weights: JSON.parse(weights),
      };
      const next = await (
        await request("/analyses", {
          method: "POST",
          body: JSON.stringify(config),
        })
      ).json();
      setRun(next.data);
      setData(null);
      setModel(null);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  }
  async function inspectVariant(id: string) {
    if (!run) return;
    try {
      setInspection(
        (
          await (
            await request(`/analyses/${run.id}/variants/${id}/cases?limit=10`)
          ).json()
        ).items,
      );
    } catch (e) {
      setError(String(e));
    }
  }
  async function download(format: string) {
    if (!run) return;
    try {
      const response = await request(
        `/analyses/${run.id}/export?format=${format}`,
      );
      const url = URL.createObjectURL(await response.blob());
      const link = document.createElement("a");
      link.href = url;
      link.download = `analysis-${run.id}.${format}`;
      link.click();
      URL.revokeObjectURL(url);
    } catch (e) {
      setError(String(e));
    }
  }
  const input = "mt-1 w-full rounded border border-slate-300 p-2 text-sm";
  const variants = (data?.items ?? []) as Row[];
  return (
    <div className="mt-8 space-y-6">
      <section className="rounded-xl border bg-white p-6 space-y-4">
        <h2 className="text-xl font-semibold">
          Process discovery from canonical events
        </h2>
        <p className="text-sm text-slate-500">
          Use Integrations to ingest simulated or external events first. Elapsed
          intervals are not employee execution time. Models infer permitted
          structure; they do not establish causality.
        </p>
        <label className="block">
          Development key
          <input
            className={input}
            type="password"
            value={key}
            onChange={(e) => setKey(e.target.value)}
          />
        </label>
        <div className="grid gap-4 sm:grid-cols-2">
          {[
            ["Connector ID", connector, setConnector],
            ["Source system", source, setSource],
            ["Department ID", department, setDepartment],
            ["Activities (comma-separated)", activity, setActivity],
            [
              "Observed terminal activities (optional, comma-separated)",
              terminals,
              setTerminals,
            ],
            ["Reference model ID (optional)", reference, setReference],
          ].map(([label, value, setter]) => (
            <label key={String(label)}>
              {String(label)}
              <input
                className={input}
                value={value as string}
                onChange={(e) =>
                  (setter as (value: string) => void)(e.target.value)
                }
              />
            </label>
          ))}
          <label>
            From (local browser time)
            <input
              type="datetime-local"
              className={input}
              value={start}
              onChange={(e) => setStart(e.target.value)}
            />
          </label>
          <label>
            Until (exclusive)
            <input
              type="datetime-local"
              className={input}
              value={end}
              onChange={(e) => setEnd(e.target.value)}
            />
          </label>
          <label>
            Inductive Miner noise threshold
            <input
              type="number"
              min="0"
              max="0.5"
              step="0.01"
              className={input}
              value={noise}
              onChange={(e) => setNoise(Number(e.target.value))}
            />
          </label>
          <label>
            Pattern support
            <input
              type="number"
              min="0.01"
              max="1"
              step="0.01"
              className={input}
              value={support}
              onChange={(e) => setSupport(Number(e.target.value))}
            />
          </label>
          <label>
            Maximum contiguous pattern length
            <input
              type="number"
              min="2"
              max="8"
              className={input}
              value={patternLength}
              onChange={(e) => setPatternLength(Number(e.target.value))}
            />
          </label>
          <label>
            Opportunity scoring weights
            <textarea
              className={input}
              value={weights}
              onChange={(e) => setWeights(e.target.value)}
            />
          </label>
        </div>
        <label className="block">
          <input
            type="checkbox"
            checked={align}
            onChange={(e) => setAlign(e.target.checked)}
          />{" "}
          Request bounded alignments
        </label>
        <button
          disabled={
            busy ||
            !key ||
            (!!run && ["pending", "running"].includes(run.status))
          }
          onClick={() => void discover()}
          className="rounded bg-teal-800 px-4 py-2 text-white disabled:opacity-40"
        >
          {busy ? "Submitting…" : "Start analysis"}
        </button>
        <button
          onClick={() => void refresh()}
          className="ml-3 rounded border px-4 py-2"
        >
          Load analysis history
        </button>
      </section>
      {error && (
        <p
          role="alert"
          className="rounded bg-red-50 p-4 text-red-800 break-all"
        >
          {error}
        </p>
      )}
      <section className="rounded-xl border bg-white p-5">
        <h2 className="font-semibold">Analysis history</h2>
        {history.map((r) => (
          <button
            key={r.id}
            onClick={() => void load(r.id)}
            className="block border-b p-2 text-left text-sm"
          >
            {r.id} · {r.status}
          </button>
        ))}
      </section>
      {run && (
        <section className="rounded-xl border bg-white p-5 space-y-4">
          <p role="status">
            {run.id} · {run.status} · {run.progress}% (phase progress)
          </p>
          <progress max={100} value={run.progress} className="w-full" />
          {run.error && <p className="text-red-800">{run.error}</p>}
          {run.models?.map((m) => (
            <p key={m.id} className="text-xs">
              Model {m.id} · version {m.version}
            </p>
          ))}
          <details>
            <summary>Process overview and event quality</summary>
            <pre className="max-h-72 overflow-auto text-xs">
              {JSON.stringify(run.summary, null, 2)}
            </pre>
          </details>
          {run.status === "completed" && (
            <>
              <div className="flex flex-wrap gap-2">
                {[
                  "graph",
                  "variants",
                  "performance",
                  "bottlenecks",
                  "conformance",
                  "patterns",
                  "opportunities",
                ].map((name) => (
                  <button
                    key={name}
                    onClick={() => {
                      setView(name);
                      setOffset(0);
                      setData(null);
                    }}
                    className={`rounded border p-2 text-sm ${view === name ? "bg-teal-800 text-white" : ""}`}
                  >
                    {name}
                  </button>
                ))}
              </div>
              <label>
                Minimum displayed edge / variant frequency
                <input
                  type="number"
                  min="1"
                  className={input}
                  value={frequency}
                  onChange={(e) => {
                    setFrequency(Math.max(1, Number(e.target.value)));
                    setOffset(0);
                  }}
                />
              </label>
              <label className="block">
                Minimum displayed transition probability
                <input
                  type="number"
                  min="0"
                  max="1"
                  step="0.05"
                  className={input}
                  value={probability}
                  onChange={(e) => setProbability(Number(e.target.value))}
                />
              </label>
              {!data ? (
                <p>Loading analysis results…</p>
              ) : view === "graph" ? (
                <>
                  <Graph
                    key={run.id + view + frequency + probability}
                    graph={data}
                    petri={false}
                    onInspect={setInspection}
                  />
                  <p className="text-xs">
                    Edge labels: frequency · outgoing probability · mean elapsed
                    hours. Red highlights the highest mean elapsed intervals;
                    width scales with observed frequency. Drag nodes, zoom or
                    pan.
                  </p>
                  <h3 className="font-semibold">Inferred Petri net</h3>
                  {model && (
                    <Graph
                      key={run.id + "petri"}
                      graph={model}
                      petri
                      onInspect={setInspection}
                    />
                  )}
                  <details>
                    <summary>Process tree</summary>
                    <pre className="overflow-auto text-xs">
                      {JSON.stringify(model?.process_tree, null, 2)}
                    </pre>
                  </details>
                </>
              ) : (
                <>
                  <pre className="max-h-[600px] overflow-auto text-xs">
                    {JSON.stringify(data, null, 2)}
                  </pre>
                  {view === "variants" &&
                    variants.map((v) => (
                      <button
                        key={String(v.id)}
                        className="block border-b py-2 text-sm"
                        onClick={() => void inspectVariant(String(v.id))}
                      >
                        Inspect {String(v.id)} ·{" "}
                        {(v.sequence as string[]).join(" → ")}
                      </button>
                    ))}
                  {typeof data.total === "number" && (
                    <div className="flex gap-4">
                      <button
                        disabled={!offset}
                        onClick={() => setOffset(Math.max(0, offset - 30))}
                      >
                        Previous
                      </button>
                      <span>
                        {offset + 1}–{Math.min(offset + 30, data.total)} of{" "}
                        {data.total}
                      </span>
                      <button
                        disabled={offset + 30 >= data.total}
                        onClick={() => setOffset(offset + 30)}
                      >
                        Next
                      </button>
                    </div>
                  )}
                </>
              )}
              {view === "variants" && (
                <div>
                  <label>
                    Reference variant ID
                    <input
                      className={input}
                      value={variantReference}
                      onChange={(e) => setVariantReference(e.target.value)}
                    />
                  </label>
                  {variants.map((v) => (
                    <button
                      className="mr-3 text-sm"
                      key={String(v.id)}
                      disabled={!variantReference}
                      onClick={() => {
                        void request(
                          `/analyses/${run.id}/variants/${encodeURIComponent(variantReference)}/compare/${v.id}`,
                        )
                          .then((r) => r.json())
                          .then((r) => setInspection(r.data))
                          .catch((e) => setError(String(e)));
                      }}
                    >
                      Compare with {String(v.id)}
                    </button>
                  ))}
                </div>
              )}
              <div className="flex gap-4">
                <button onClick={() => void download("pnml")}>
                  Export PNML model
                </button>
                <button onClick={() => void download("json")}>
                  Export analysis report
                </button>
              </div>
              <p className="text-xs text-slate-500">
                Opportunity scores are transparent heuristics. Savings are
                scenarios, not measured labor reductions or safety approval. No
                automation executes.
              </p>
            </>
          )}
        </section>
      )}
      {inspection !== null && (
        <section className="rounded-xl border bg-white p-5">
          <h2 className="font-semibold">Node, transition or case inspection</h2>
          <pre className="max-h-96 overflow-auto text-xs">
            {JSON.stringify(inspection, null, 2)}
          </pre>
        </section>
      )}
    </div>
  );
}
