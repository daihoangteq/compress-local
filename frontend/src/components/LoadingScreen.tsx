
interface LoadingScreenProps {
  /** Optional message to display below the spinner. Default: "Checking server status…" */
  message?: string;
}

export function LoadingScreen({
  message = "Checking server status…",
}: LoadingScreenProps) {
  return (
    <div className="fixed inset-0 z-50 flex flex-col items-center justify-center bg-gray-950">
      {/* Animated spinner */}
      <div
        className="w-12 h-12 rounded-full border-4 border-gray-700 border-t-blue-500 animate-spin"
        role="status"
        aria-label="Loading"
      />
      {/* Status message */}
      <p className="mt-4 text-gray-400 text-sm tracking-wide">{message}</p>
    </div>
  );
}
