from llm.interface import LLMAdvisor


class GroundedMockAdvisor(LLMAdvisor):
    """Grounded-only template generator; does not infer risk."""

    def explain_and_remediate(self, finding: dict, evidence: dict, policy: dict) -> dict:
        return {
            "explanation": (
                f"Finding {finding.get('finding_id', 'N/A')} violates {finding.get('policy_reference')} based on evidence: {evidence}."
            ),
            "remediation_steps": [
                finding.get("remediation", "Review and remediate per policy."),
                f"Validate control alignment with policy controls: {policy.get('controls', {})}",
            ],
        }
