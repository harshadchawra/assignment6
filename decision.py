from pathlib import Path

from llm_gateway_v3 import LLMGatewayV3
from schemas import DecisionOutput


class DecisionLayer:
    def __init__(self):
        self.gateway = LLMGatewayV3()
        self.system_prompt = Path("prompts/decision.txt").read_text(encoding="utf-8")

    def run(self, context: str) -> DecisionOutput:
        return self.gateway.structured_completion(
            system_prompt=self.system_prompt,
            user_prompt=context,
            response_model=DecisionOutput,
        )
