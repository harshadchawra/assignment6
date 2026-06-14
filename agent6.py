from __future__ import annotations

import asyncio
import json
import sys
from pathlib import Path

from action import ActionLayer
from decision import DecisionLayer
from memory import DurableMemory
from perception import PerceptionLayer
from schemas import AgentState, PerceptionInput

RUNS_DIR = Path("state/runs")
RUNS_DIR.mkdir(parents=True, exist_ok=True)


class AutonomousResearchAgent:
    def __init__(self):
        self.memory = DurableMemory()
        self.perception = PerceptionLayer()
        self.decision = DecisionLayer()
        self.action = ActionLayer()

    async def run(self, user_query: str):
        await self.action.initialize()

        try:
            state = AgentState()
            memory = self.memory.load()

            while state.iteration < state.max_iterations:
                state.iteration += 1

                print(f"\n=== ITERATION {state.iteration} ===")

                perception_input = PerceptionInput(
                    user_query=user_query,
                    memory=memory.records,
                    previous_observations=state.observations,
                )

                perception_result = self.perception.run(perception_input)

                decision_context = json.dumps(
                    {
                        "query": user_query,
                        "perception": perception_result.model_dump(),
                        "observations": state.observations,
                        "iteration": state.iteration,
                    },
                    indent=2,
                )

                decision_result = self.decision.run(decision_context)

                print(decision_result.model_dump_json(indent=2))

                if decision_result.should_finish:
                    print("\n=== FINAL ANSWER ===")
                    print(decision_result.final_answer.answer)
                    return decision_result.final_answer

                for action in decision_result.actions:
                    result = await self.action.execute(action)

                    observation = (
                        f"TOOL={result.tool_name}\n"
                        f"SUCCESS={result.success}\n"
                        f"OUTPUT={result.output}"
                    )

                    state.observations.append(observation)

                memory = self.memory.load()

            raise RuntimeError("Agent exceeded maximum iterations")

        finally:
            await self.action.shutdown()


async def main():
    if len(sys.argv) < 2:
        print("Usage: uv run agent6.py \"your query\"")
        return

    query = sys.argv[1]
    agent = AutonomousResearchAgent()
    await agent.run(query)


if __name__ == "__main__":
    asyncio.run(main())
