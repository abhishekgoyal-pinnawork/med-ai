"use client";

import { useCallback, useEffect, useState } from "react";
import { RefreshCw, CheckCircle2, AlertCircle } from "lucide-react";

interface HealthResponse {
  status: string;
  service: string;
  version: string;
}

type FetchState =
  | { kind: "loading" }
  | { kind: "ok"; data: HealthResponse }
  | { kind: "error"; message: string };

const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export default function HomePage() {
  const [state, setState] = useState<FetchState>({ kind: "loading" });

  const checkHealth = useCallback(async () => {
    setState({ kind: "loading" });
    try {
      const response = await fetch(`${API_BASE_URL}/health`, {
        cache: "no-store",
      });
      if (!response.ok) {
        throw new Error(`API returned status ${response.status}`);
      }
      const data = (await response.json()) as HealthResponse;
      setState({ kind: "ok", data });
    } catch (err) {
      const message =
        err instanceof Error ? err.message : "Unable to reach the API";
      setState({ kind: "error", message });
    }
  }, []);

  useEffect(() => {
    void checkHealth();
  }, [checkHealth]);

  return (
    <main className="min-h-screen px-6 py-12">
      <div className="mx-auto max-w-2xl">
        <header className="mb-8 flex items-center justify-between border-b border-[var(--border)] pb-4">
          <div>
            <p className="text-xs font-medium tracking-[0.04em] uppercase text-[var(--muted)]">
              Milestone M0 · Foundations
            </p>
            <h1 className="mt-1 text-2xl font-semibold tracking-tight text-[var(--ink)]">
              MediFlow AI
            </h1>
          </div>
          <button
            type="button"
            onClick={() => void checkHealth()}
            className="inline-flex h-9 items-center gap-2 rounded-[6px] border border-[var(--border)] bg-[var(--surface)] px-3 text-sm font-medium text-[var(--ink)] transition-colors hover:bg-[var(--surface-2)] focus:outline-none focus:ring-2 focus:ring-[var(--primary)] focus:ring-offset-2"
          >
            <RefreshCw className="h-4 w-4" strokeWidth={1.5} />
            Check API
          </button>
        </header>

        <section
          aria-live="polite"
          className="rounded-[10px] border border-[var(--border)] bg-[var(--surface)] p-6"
        >
          <div className="flex items-center justify-between">
            <h2 className="text-base font-medium text-[var(--ink)]">
              Backend API Health
            </h2>
            {state.kind === "ok" && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[var(--success-tint)] px-2.5 py-0.5 text-xs font-medium text-[var(--success)]">
                <CheckCircle2 className="h-3.5 w-3.5" strokeWidth={1.5} />
                Connected
              </span>
            )}
            {state.kind === "error" && (
              <span className="inline-flex items-center gap-1.5 rounded-full bg-[var(--danger-tint)] px-2.5 py-0.5 text-xs font-medium text-[var(--danger)]">
                <AlertCircle className="h-3.5 w-3.5" strokeWidth={1.5} />
                Unavailable
              </span>
            )}
          </div>

          <p className="mt-2 text-sm text-[var(--muted)]">
            Endpoint:{" "}
            <code className="font-mono-code text-[var(--ink-2)]">
              {API_BASE_URL}/health
            </code>
          </p>

          {state.kind === "loading" && (
            <div className="mt-4 space-y-2" aria-label="Loading API status">
              <div className="h-4 w-40 animate-pulse rounded bg-[var(--surface-2)]" />
              <div className="h-4 w-56 animate-pulse rounded bg-[var(--surface-2)]" />
            </div>
          )}

          {state.kind === "ok" && (
            <dl className="mt-4 grid grid-cols-3 gap-4 border-t border-[var(--border)] pt-4 text-sm">
              <div>
                <dt className="text-xs text-[var(--muted)]">Status</dt>
                <dd className="font-mono-code mt-1 font-medium text-[var(--ink)]">
                  {state.data.status}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--muted)]">Service</dt>
                <dd className="font-mono-code mt-1 font-medium text-[var(--ink)]">
                  {state.data.service}
                </dd>
              </div>
              <div>
                <dt className="text-xs text-[var(--muted)]">Version</dt>
                <dd className="font-mono-code mt-1 font-medium text-[var(--ink)]">
                  {state.data.version}
                </dd>
              </div>
            </dl>
          )}

          {state.kind === "error" && (
            <div className="mt-4 rounded-[6px] border border-[var(--border)] bg-[var(--surface-2)] p-3 text-sm text-[var(--ink-2)]">
              <p className="font-medium text-[var(--ink)]">
                We couldn&apos;t reach the backend API.
              </p>
              <p className="mt-1 text-xs text-[var(--muted)]">
                {state.message}. Make sure the API container is running on{" "}
                {API_BASE_URL} and retry.
              </p>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}
