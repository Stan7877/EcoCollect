export default function SkeletonPanel({ lines = 3 }) {
  return (
    <div className="skeleton-panel">
      {Array.from({ length: lines }).map((_, idx) => (
        <div key={idx} className="skeleton-line" />
      ))}
    </div>
  );
}
