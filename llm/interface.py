from abc import ABC, abstractmethod


class LLMAdvisor(ABC):
    @abstractmethod
    def explain_and_remediate(self, finding: dict, evidence: dict, policy: dict) -> dict:
        raise NotImplementedError
