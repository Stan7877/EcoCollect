from __future__ import annotations

from collections import defaultdict

from backend.services.data_service import DataService
from backend.services.level2_service import Level2Service


class Level3Service:
    def __init__(self, data_service: DataService | None = None, level2_service: Level2Service | None = None) -> None:
        self.data_service = data_service or DataService()
        self.level2_service = level2_service or Level2Service(self.data_service)

    def run(self, level2_result: dict | None = None) -> dict:
        data = self.data_service.load()
        lvl2 = level2_result or self.level2_service.run()
        frequency_per_day = max(1, int(data.get("service_frequency_per_day", 1)))

        schedule = defaultdict(list)
        slot_cursor = 0
        slots = data["time_slots"]

        for assignment in lvl2["assignments"]:
            for zid in assignment["zone_ids"]:
                for _ in range(frequency_per_day):
                    slot = slots[slot_cursor % len(slots)]
                    slot_cursor += 1
                    schedule[slot["id"]].append(
                        {
                            "truck_id": assignment["truck_id"],
                            "zone_id": zid,
                            "start_hour": slot["start_hour"],
                            "end_hour": slot["end_hour"],
                        }
                    )

        valid = True
        errors = []
        for slot_id, items in schedule.items():
            seen = set()
            for item in items:
                key = (slot_id, item["truck_id"])
                if key in seen:
                    valid = False
                    errors.append(f"Truck {item['truck_id']} duplicated in slot {slot_id}")
                seen.add(key)

        return {
            "weekly_schedule": schedule,
            "validation": {
                "is_valid": valid,
                "errors": errors,
                "slots_used": len([k for k, v in schedule.items() if v]),
                "service_frequency_per_day": frequency_per_day,
            },
        }
