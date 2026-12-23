"use client";
import { useEffect, useState } from "react";
import Simulation from "./simulation";
import Mining from "./mining";
import Integrations from "./integrations";
const sections = [
  "Overview",
  "Enterprise Simulation",
  "Integrations",
  "Process Intelligence",
  "Automation Studio",
  "AI Agents",
  "ML Intelligence",
  "Execution History",
  "Approval Centre",
  "Audit Logs",
  "Settings",
];
export default function Home() {
  const [active, setActive] = useState("Overview");
  const [status, setStatus] = useState("Checking");
  useEffect(() => {
    let disposed = false;
    const controller = new AbortController();
    async function check() {
      try {
        const response = await fetch(
          `${process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000"}/api/v1/readiness`,
          {
            signal: AbortSignal.any([
              controller.signal,
              AbortSignal.timeout(5000),
            ]),
            cache: "no-store",
          },
        );
        const body = await response.json();
        if (!disposed)
          setStatus(
            response.ok && body.status === "ready"
              ? "Connected"
              : "Dependencies unavailable",
          );
      } catch {
        if (!disposed) setStatus("Backend unreachable");
      }
    }
    void check();
    const timer = setInterval(check, 15000);
    return () => {
      disposed = true;
      controller.abort();
      clearInterval(timer);
    };
  }, []);
  return (
    <div className="min-h-screen md:grid md:grid-cols-[250px_1fr]">
      <aside className="bg-[#122a2c] text-white p-6">
        <div className="text-2xl font-semibold tracking-tight">◈ Automata</div>
        <p className="mt-2 text-xs text-teal-200">ENTERPRISE AUTOMATION</p>
        <nav aria-label="Main navigation" className="mt-10 grid gap-1">
          {sections.map((name) => (
            <button
              key={name}
              onClick={() => setActive(name)}
              aria-current={active === name ? "page" : undefined}
              className={`rounded-lg px-3 py-3 text-left text-sm ${active === name ? "bg-white/10 text-white" : "text-slate-300 hover:bg-white/5"}`}
            >
              {name}
            </button>
          ))}
        </nav>
        <p className="mt-12 text-xs text-slate-400">
          v0.2.0 · Enterprise Simulation
        </p>
      </aside>
      <main>
        <header className="border-b border-slate-200 bg-white px-8 py-5 flex flex-wrap justify-between gap-3">
          <span className="text-sm text-slate-500">Workspace / {active}</span>
          <span role="status" className="text-sm">
            {status === "Connected" ? "●" : "○"} {status}
          </span>
        </header>
        <div className="mx-auto max-w-6xl px-8 py-12">
          <p className="text-xs font-semibold tracking-widest text-teal-700">
            MILESTONE 02
          </p>
          <h1 className="mt-3 text-4xl font-semibold tracking-tight">
            {active}
          </h1>
          <p className="mt-4 max-w-2xl text-slate-500 leading-relaxed">
            The foundation for intelligent, accountable business automation.
          </p>
          {active === "Process Intelligence" ? (
            <Mining />
          ) : active === "Integrations" ? (
            <Integrations />
          ) : active === "Enterprise Simulation" ? (
            <Simulation />
          ) : active === "Overview" ? (
            <>
              <section className="mt-10 rounded-xl border border-slate-200 bg-white p-8">
                <span className="rounded-full bg-teal-50 px-3 py-1 text-xs text-teal-800">
                  Foundation implementation
                </span>
                <h2 className="mt-6 text-2xl font-semibold">
                  Build on a connected foundation.
                </h2>
                <p className="mt-3 max-w-xl text-slate-500 leading-relaxed">
                  The application shell and service readiness API are available.
                  Business process discovery, workflow execution, and machine
                  learning are planned for future milestones.
                </p>
              </section>
              <div className="mt-6 grid gap-6 lg:grid-cols-3">
                {[
                  "Discover processes",
                  "Design workflows",
                  "Execute with oversight",
                ].map((name) => (
                  <section
                    key={name}
                    className="rounded-xl border border-slate-200 bg-white p-6"
                  >
                    <p className="text-xs text-slate-500">PLANNED</p>
                    <h2 className="mt-4 font-semibold">{name}</h2>
                    <p className="mt-3 text-sm text-slate-500">
                      Scheduled for a future milestone.
                    </p>
                  </section>
                ))}
              </div>
            </>
          ) : (
            <section className="mt-10 rounded-xl border border-slate-200 bg-white p-8">
              <h2 className="text-xl font-semibold">
                Scheduled for a future milestone
              </h2>
              <p className="mt-3 text-slate-500">
                {active} has no operational features in Milestone 1.
              </p>
            </section>
          )}
          <p className="mt-10 text-xs text-slate-500">
            Connectivity refreshes every 15 seconds and checks PostgreSQL and
            Redis through the backend.
          </p>
        </div>
      </main>
    </div>
  );
}
