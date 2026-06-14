from __future__ import annotations

import json
from pathlib import Path

from schemas import AgentMemory, MemoryRecord

STATE_DIR = Path("state")
STATE_DIR.mkdir(exist_ok=True)

MEMORY_PATH = STATE_DIR / "memory.json"


class DurableMemory:
    def __init__(self):
        if not MEMORY_PATH.exists():
            self.save(AgentMemory())

    def load(self) -> AgentMemory:
        if not MEMORY_PATH.exists():
            self.save(AgentMemory())

        data = json.loads(MEMORY_PATH.read_text(encoding="utf-8"))
        return AgentMemory.model_validate(data)

    def save(self, memory: AgentMemory):
        MEMORY_PATH.write_text(
            memory.model_dump_json(indent=2),
            encoding="utf-8",
        )

    def add_records(self, records: list[MemoryRecord]):
        memory = self.load()
        memory.records.extend(records)
        self.save(memory)

    def search(self, query: str) -> list[MemoryRecord]:
        memory = self.load()
        query_lower = query.lower()
        matches: list[MemoryRecord] = []

        for record in memory.records:
            combined = f"{record.key} {record.value}".lower()
            if query_lower in combined:
                matches.append(record)

        return matches

    def clear(self):
        self.save(AgentMemory())
