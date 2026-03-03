import React from "react";

interface LayoutProps {
  children: React.ReactNode;
}

export function Layout({ children }: LayoutProps) {
  return (
    <div className="min-h-screen bg-gray-950 text-gray-100 flex flex-col">
      <header className="flex items-center justify-between px-6 py-4 border-b border-gray-800">
        <h1 className="text-xl font-bold tracking-wide">TinyMedia</h1>
        <span className="flex items-center gap-2">
          <span className="w-3 h-3 rounded-full bg-green-500" title="Healthy" />
          <span className="text-xs">health</span>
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
