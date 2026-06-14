from __future__ import annotations

from enum import Enum
from typing import Any
from pydantic import BaseModel, Field


class ToolName(str, Enum):
    WEB_SEARCH = "web_search"
    FETCH_URL = "fetch_url"
    READ_FILE = "read_file"
    LIST_DIR = "list_dir"
    CREATE_FILE = "create_file"
    UPDATE_FILE = "update_file"
    EDIT_FILE = "edit_file"
    GET_TIME = "get_time"
    CURRENCY_CONVERT = "currency_convert"


class UserQuery(BaseModel):
    query: str


class MemoryRecord(BaseModel):
    key: str
    value: str
    importance: int = Field(ge=1, le=10, default=5)


class AgentMemory(BaseModel):
    records: list[MemoryRecord] = Field(default_factory=list)


class PerceptionInput(BaseModel):
    user_query: str
    memory: list[MemoryRecord]
    previous_observations: list[str] = Field(default_factory=list)


class PerceptionOutput(BaseModel):
    intent: str
    relevant_memory: list[str] = Field(default_factory=list)
    extracted_entities: list[str] = Field(default_factory=list)
    constraints: list[str] = Field(default_factory=list)
    knowledge_gaps: list[str] = Field(default_factory=list)


class ToolArguments(BaseModel):
    arguments: dict[str, Any]


class ToolAction(BaseModel):
    tool_name: ToolName
    arguments: dict[str, Any]
    reasoning: str


class FinalAnswer(BaseModel):
    answer: str
    files_created: list[str] = Field(default_factory=list)


class DecisionOutput(BaseModel):
    should_finish: bool
    reasoning: str
    actions: list[ToolAction] = Field(default_factory=list)
    final_answer: FinalAnswer | None = None


class ToolResult(BaseModel):
    tool_name: str
    success: bool
    output: Any


class ReflectionOutput(BaseModel):
    task_complete: bool
    missing_information: list[str] = Field(default_factory=list)
    memory_updates: list[MemoryRecord] = Field(default_factory=list)


class AgentState(BaseModel):
    iteration: int = 0
    max_iterations: int = 8
    observations: list[str] = Field(default_factory=list)
