export function createTruckAnimator(polylineCoordinates, speedMps = 8.0) {
  let playing = false;
  let speedMultiplier = 1;
  let lastTs = 0;
  let traveled = 0;
  let frameId = null;

  const coords = polylineCoordinates.map(([lng, lat]) => ({ lat, lng }));
  const segments = [];
  let totalDistance = 0;

  for (let i = 0; i < coords.length - 1; i += 1) {
    const a = coords[i];
    const b = coords[i + 1];
    const dist = haversineMeters(a.lat, a.lng, b.lat, b.lng);
    segments.push({ a, b, dist, start: totalDistance, end: totalDistance + dist });
    totalDistance += dist;
  }

  function interpolatePosition(distance) {
    if (!segments.length) return coords[0] || { lat: 0, lng: 0 };
    const d = Math.min(distance, totalDistance);
    const segment = segments.find((s) => d <= s.end) || segments[segments.length - 1];
    const local = segment.dist > 0 ? (d - segment.start) / segment.dist : 1;
    return {
      lat: segment.a.lat + (segment.b.lat - segment.a.lat) * local,
      lng: segment.a.lng + (segment.b.lng - segment.a.lng) * local
    };
  }

  function loop(ts, onUpdate) {
    if (!playing) return;
    if (!lastTs) {
      lastTs = ts;
    }
    const dt = (ts - lastTs) / 1000;
    lastTs = ts;

    traveled += dt * speedMps * speedMultiplier;
    if (totalDistance > 0 && traveled > totalDistance) {
      traveled %= totalDistance;
    }

    onUpdate(interpolatePosition(traveled), {
      traveled,
      totalDistance,
      progress: totalDistance > 0 ? traveled / totalDistance : 1
    });

    if (playing) {
      frameId = window.requestAnimationFrame((nextTs) => loop(nextTs, onUpdate));
    }
  }

  return {
    play(onUpdate) {
      if (playing) return;
      playing = true;
      lastTs = 0;
      frameId = window.requestAnimationFrame((ts) => loop(ts, onUpdate));
    },
    pause() {
      playing = false;
      if (frameId) {
        window.cancelAnimationFrame(frameId);
        frameId = null;
      }
    },
    setSpeed(multiplier) {
      speedMultiplier = multiplier;
    },
    reset() {
      traveled = 0;
      lastTs = 0;
    },
    isPlaying() {
      return playing;
    },
    getPosition() {
      return interpolatePosition(traveled);
    }
  };
}

function haversineMeters(lat1, lng1, lat2, lng2) {
  const R = 6371000;
  const toRad = (value) => (value * Math.PI) / 180;
  const dLat = toRad(lat2 - lat1);
  const dLng = toRad(lng2 - lng1);
  const phi1 = toRad(lat1);
  const phi2 = toRad(lat2);

  const a =
    Math.sin(dLat / 2) ** 2 +
    Math.cos(phi1) * Math.cos(phi2) * Math.sin(dLng / 2) ** 2;

  return R * 2 * Math.atan2(Math.sqrt(a), Math.sqrt(1 - a));
}
