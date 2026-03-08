from __future__ import annotations

from backend.models.entities import RuntimeSimulationState


class SimulationService:
    def __init__(self) -> None:
        self.state = RuntimeSimulationState()
        self.events: list[dict] = []
        self.history: list[dict] = []

    def start(self, speed_multiplier: int = 1) -> dict:
        self.state.running = True
        self.state.speed_multiplier = speed_multiplier
        self.state.elapsed_seconds = 0.0
        self.events = []
        self.history = []
        return self.status()

    def stop(self) -> dict:
        self.state.running = False
        return self.status()

    def tick(self, dt_seconds: float) -> dict:
        if self.state.running:
            self.state.elapsed_seconds += dt_seconds * self.state.speed_multiplier
            snapshot = {
                "t": round(self.state.elapsed_seconds, 2),
                "events": len(self.events),
                "speed_multiplier": self.state.speed_multiplier,
            }
            self.history.append(snapshot)
        return self.status()

    def inject_event(self, event_type: str, severity: str = "medium", detail: str = "") -> dict:
        event = {
            "type": event_type,
            "severity": severity,
            "detail": detail,
            "at_elapsed_seconds": round(self.state.elapsed_seconds, 2),
        }
        self.events.append(event)
        return event

    def trigger_reoptimization(self) -> dict:
        event = self.inject_event("reoptimization", severity="high", detail="Manual reoptimization trigger")
        return {"triggered": True, "event": event}

    def status(self) -> dict:
        return {
            "running": self.state.running,
            "speed_multiplier": self.state.speed_multiplier,
            "elapsed_seconds": round(self.state.elapsed_seconds, 2),
            "truck_positions": self.state.truck_positions,
            "events": self.events[-20:],
            "history": self.history[-200:],
        }
