const API_BASE_URL = import.meta.env.VITE_API_BASE_URL || "http://localhost:5000";

async function parseResponse(response, path) {
  if (!response.ok) {
    throw new Error(`API error on ${path}: ${response.status}`);
  }
  return response.json();
}

export async function fetchJson(path) {
  const response = await fetch(`${API_BASE_URL}${path}`);
  return parseResponse(response, path);
}

export async function postJson(path, payload = {}) {
  const response = await fetch(`${API_BASE_URL}${path}`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload)
  });
  return parseResponse(response, path);
}

export function streamSimulationStatus(onMessage, onError) {
  const wsUrl = API_BASE_URL.replace(/^http/, "ws") + "/ws/simulation";
  let socket;
  try {
    socket = new WebSocket(wsUrl);
    socket.onmessage = (event) => {
      try {
        onMessage(JSON.parse(event.data));
      } catch {
        // no-op
      }
    };
    socket.onerror = () => {
      if (onError) {
        onError(new Error("WebSocket unavailable"));
      }
    };
  } catch (error) {
    if (onError) {
      onError(error);
    }
  }
  return () => {
    if (socket && socket.readyState <= 1) {
      socket.close();
    }
  };
}
