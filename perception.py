from pathlib import Path

from llm_gateway_v3 import LLMGatewayV3
from schemas import PerceptionInput, PerceptionOutput


class PerceptionLayer:
    def __init__(self):
        self.gateway = LLMGatewayV3()
        self.system_prompt = Path("prompts/perception.txt").read_text(encoding="utf-8")

    def run(self, data: PerceptionInput) -> PerceptionOutput:
        return self.gateway.structured_completion(
            system_prompt=self.system_prompt,
            user_prompt=data.model_dump_json(indent=2),
            response_model=PerceptionOutput,
        )
