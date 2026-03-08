import { useEffect, useState } from "react";

export default function AnimatedCounter({ value, decimals = 0, suffix = "", duration = 900 }) {
  const [display, setDisplay] = useState(0);

  useEffect(() => {
    let raf;
    let start;
    const from = display;
    const delta = value - from;

    function animate(ts) {
      if (!start) {
        start = ts;
      }
      const progress = Math.min((ts - start) / duration, 1);
      const eased = 1 - (1 - progress) ** 3;
      setDisplay(from + delta * eased);
      if (progress < 1) {
        raf = requestAnimationFrame(animate);
      }
    }

    raf = requestAnimationFrame(animate);
    return () => cancelAnimationFrame(raf);
  }, [value]);

  return <>{display.toFixed(decimals)}{suffix}</>;
}
