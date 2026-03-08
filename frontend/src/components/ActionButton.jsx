export default function ActionButton({ loading = false, selected = false, children, className = "", ...props }) {
  return (
    <button
      {...props}
      className={`${className} ${selected ? "is-selected" : ""}`.trim()}
      aria-busy={loading}
      disabled={loading || props.disabled}
    >
      {loading && <span className="btn-spinner" aria-hidden="true" />}
      <span>{children}</span>
    </button>
  );
}
