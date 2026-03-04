
interface StatusAlertProps {
  severity: "warning" | "error";
  message: string;
  onRetry?: () => void;
  onDismiss?: () => void;
}

const severityStyles = {
  warning: {
    container: "bg-yellow-900/60 border-yellow-600 text-yellow-200",
    icon: "⚠️",
    retryBtn: "text-yellow-300 hover:text-yellow-100",
    closeBtn: "text-yellow-400 hover:text-yellow-200",
  },
  error: {
    container: "bg-red-900/60 border-red-600 text-red-200",
    icon: "❌",
    retryBtn: "text-red-300 hover:text-red-100",
    closeBtn: "text-red-400 hover:text-red-200",
  },
};

export function StatusAlert({
  severity,
  message,
  onRetry,
  onDismiss,
}: StatusAlertProps) {
  const styles = severityStyles[severity];

  return (
    <div
      className={`flex items-center gap-3 px-4 py-3 mb-4 rounded-lg border ${styles.container}`}
      role="alert"
    >
      {/* Icon */}
      <span className="text-lg flex-shrink-0" aria-hidden="true">
        {styles.icon}
      </span>

      {/* Message */}
      <p className="flex-1 text-sm font-medium">{message}</p>

      {/* Retry button (optional) */}
      {onRetry && (
        <button
          type="button"
          onClick={onRetry}
          className={`text-sm font-semibold underline ${styles.retryBtn}`}
        >
          Retry
        </button>
      )}

      {/* Dismiss button (optional) */}
      {onDismiss && (
        <button
          type="button"
          onClick={onDismiss}
          className={`text-lg leading-none ${styles.closeBtn}`}
          aria-label="Dismiss alert"
        >
          ×
        </button>
      )}
    </div>
  );
}
