export default function ModeToggle({ mode, onChange }) {
  return (
    <div className="mode-toggle" role="tablist" aria-label="Routing mode">
      <button className={mode === "naive" ? "active" : ""} onClick={() => onChange("naive")}>Naive Mode</button>
      <button className={mode === "optimized" ? "active" : ""} onClick={() => onChange("optimized")}>Optimized Mode</button>
    </div>
  );
}
