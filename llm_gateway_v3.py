from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Type

from openai import OpenAI
from pydantic import BaseModel
from dotenv import load_dotenv

from schemas import DecisionOutput, FinalAnswer, PerceptionOutput, ToolAction, ToolName


class LLMGatewayV3:
    def __init__(self):
        # Load .env from the project root next to this module.
        dotenv_path = Path(__file__).resolve().parent / ".env"
        if dotenv_path.exists():
            load_dotenv(dotenv_path=dotenv_path, override=True)
        else:
            load_dotenv(override=True)

        self.use_mock = os.environ.get("USE_MOCK_LLM", "false").strip().lower() in ("1", "true", "yes")
        api_key = os.environ.get("OPENAI_API_KEY")

        if not api_key and dotenv_path.exists():
            try:
                text = dotenv_path.read_text(encoding="utf-8")
                for line in text.splitlines():
                    line = line.strip()
                    if not line or line.startswith("#"):
                        continue
                    if line.startswith("OPENAI_API_KEY"):
                        parts = line.split("=", 1)
                        if len(parts) == 2:
                            val = parts[1].strip()
                            if (val.startswith('"') and val.endswith('"')) or (val.startswith("'") and val.endswith("'")):
                                val = val[1:-1]
                            if val:
                                os.environ["OPENAI_API_KEY"] = val
                                api_key = val
                                break
            except Exception:
                api_key = os.environ.get("OPENAI_API_KEY")

        if not api_key and not self.use_mock:
            raise RuntimeError("OPENAI_API_KEY not set. Add it to .env or export it in your environment.")

        self.mock = self.use_mock or api_key is None
        self.client = OpenAI(api_key=api_key) if not self.mock else None
        self.model = os.environ.get("OPENAI_MODEL", "gpt-4.1-mini")

    def structured_completion(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[BaseModel],
    ) -> BaseModel:
        if self.mock:
            return self._mock_structured_completion(user_prompt=user_prompt, response_model=response_model)

        response = self.client.chat.completions.create(
            model=self.model,
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            response_format={"type": "json_object"},
            temperature=0.2,
        )

        content = response.choices[0].message.content
        data = json.loads(content)

        return response_model.model_validate(data)

    def _mock_structured_completion(
        self,
        user_prompt: str,
        response_model: Type[BaseModel],
    ) -> BaseModel:
        name = response_model.__name__

        if name == "PerceptionOutput":
            return PerceptionOutput.model_validate(
                {
                    "intent": "research",
                    "relevant_memory": [],
                    "extracted_entities": [],
                    "constraints": [],
                    "knowledge_gaps": ["Need to inspect the query and available tools."],
                }
            )

        if name == "DecisionOutput":
            iteration = 1
            query = ""
            tool_path = "setup.md"
            try:
                payload = json.loads(user_prompt)
                iteration = int(payload.get("iteration", 1))
                query = str(payload.get("query", ""))
            except Exception:
                pass

            tool_path = "setup.md" if "setup.md" in query.lower() else "output.txt"

            if iteration == 1:
                file_content = f"""# Project Setup for {query}

## Goal
Create a FastAPI application with async SQLAlchemy data access, database models, and a developer-friendly setup guide.

## Dependencies
- fastapi
- uvicorn
- sqlalchemy
- asyncpg
- pydantic
- alembic

## Recommended file structure
- `main.py` — FastAPI application entrypoint
- `database.py` — async engine and session management
- `models.py` — SQLAlchemy ORM models
- `schemas.py` — Pydantic request/response schemas
- `crud.py` — async database operations
- `routers.py` — API routes
- `setup.md` — this startup guide

## Key implementation notes
1. Use `create_async_engine` and `sessionmaker` from `sqlalchemy.ext.asyncio`.
2. Define `Base = declarative_base()` and async models such as `User` with `id`, `email`, `created_at`.
3. Use `AsyncSession` in dependency injection for route handlers.
4. Keep request validation with Pydantic schemas and response models.
5. Add routes like `GET /users`, `POST /users`, and database creation helpers.

## Example commands
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install fastapi uvicorn sqlalchemy asyncpg alembic pydantic
uvicorn main:app --reload
```

## Next steps
- Create `database.py` with async engine and session utilities.
- Create `models.py` and `schemas.py` for your domain.
- Implement `routers.py` and wire it into `main.py`.
- Use Alembic for migrations and document `alembic init` / `alembic revision --autogenerate`.

## Notes
This is a mock-generated setup guide to help you bootstrap the requested project.
"""
                action = {
                    "tool_name": ToolName.CREATE_FILE.value,
                    "arguments": {
                        "path": tool_path,
                        "content": file_content,
                    },
                    "reasoning": "Create a realistic startup guide for a FastAPI async SQLAlchemy project.",
                }
                return DecisionOutput.model_validate(
                    {
                        "should_finish": False,
                        "reasoning": "Using a mock-generated setup guide to bootstrap the requested project.",
                        "actions": [action],
                        "final_answer": None,
                    }
                )

            return DecisionOutput.model_validate(
                {
                    "should_finish": True,
                    "reasoning": "Mock agent completed the task after applying the requested action.",
                    "actions": [],
                    "final_answer": {
                        "answer": "Mock execution complete. Check the workspace for generated files.",
                        "files_created": [tool_path],
                    },
                }
            )

        return response_model.model_validate({})
