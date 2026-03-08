export default function ToastStack({ notifications, onDismiss }) {
  if (!notifications?.length) {
    return null;
  }

  return (
    <div className="toast-stack" role="status" aria-live="polite">
      {notifications.map((toast) => (
        <div key={toast.id} className={`toast-item ${toast.type || "info"}`}>
          <span>{toast.message}</span>
          <button type="button" onClick={() => onDismiss(toast.id)} aria-label="Dismiss notification">
            x
          </button>
        </div>
      ))}
    </div>
  );
}
