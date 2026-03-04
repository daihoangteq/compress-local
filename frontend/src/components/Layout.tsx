
import React from "react";

interface LayoutProps {
  children: React.ReactNode;
  /**
   * Represents the app's connection + dependency status.
   * - "healthy"  → green dot  (backend up, FFmpeg available)
   * - "degraded" → amber dot  (backend up, FFmpeg missing)
   * - "error"    → red dot    (backend unreachable)
   * - "loading"  → grey dot   (health check in-flight)
   */
  healthIndicator?: "healthy" | "degraded" | "error" | "loading";
}

const indicatorConfig: Record<
  NonNullable<LayoutProps["healthIndicator"]>,
  { color: string; title: string; label: string }
> = {
  healthy:  { color: "bg-green-500",  title: "Healthy — all systems go",          label: "healthy" },
  degraded: { color: "bg-yellow-500", title: "Degraded — FFmpeg not installed",   label: "degraded" },
  error:    { color: "bg-red-500",    title: "Error — backend unreachable",       label: "error" },
  loading:  { color: "bg-gray-500",   title: "Checking server status…",           label: "checking…" },
};

export function Layout({
  children,
  healthIndicator = "loading",
}: LayoutProps) {
  const indicator = indicatorConfig[healthIndicator];

  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      <header className="flex items-center justify-between px-6 py-4 border-b border-gray-800">
        <h1 className="text-xl font-bold tracking-wide">TinyMedia</h1>
        <span className="flex items-center gap-2">
          <span
            className={`w-3 h-3 rounded-full ${indicator.color}`}
            title={indicator.title}
          />
          <span className="text-xs">{indicator.label}</span>
        </span>
      </header>
      <main className="flex-1 flex flex-col items-center justify-center px-4 py-8">
        <div className="w-full max-w-3xl">{children}</div>
      </main>
      <footer className="px-6 py-3 text-xs text-gray-500 border-t border-gray-800 text-center">
        TinyMedia &copy; 2026 &mdash; v1.0
      </footer>
    </div>
  );
}
