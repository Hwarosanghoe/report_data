
class DecisionEngine:

    def decide(self, policy_result, conformal_result=None):

        policy_decision = policy_result["policy_decision"]

        # Gate 1: Security escalation
        if policy_decision == "SECURITY_ESCALATION":

            return {
                "decision": "SECURITY_ESCALATION",
                "action": "ESCALATE_TO_SECURITY",
                "reason": policy_result["reason"]
            }

        # Gate 1: Human review
        if policy_decision == "HUMAN_REVIEW":

            return {
                "decision": "HUMAN_REVIEW",
                "action": "MANUAL_REVIEW",
                "reason": policy_result["reason"]
            }

        if conformal_result is None:

            return {
                "decision": "HUMAN_REVIEW",
                "action": "MANUAL_REVIEW",
                "reason": "Conformal verification unavailable"
            }

        prediction_set = set(
            conformal_result.get("prediction_set", [])
        )

        # Gate 1 + Gate 2: Spam
        if policy_decision == "SPAM":

            if prediction_set == {"spam"}:

                return {
                    "decision": "SPAM",
                    "action": "QUARANTINE_CANDIDATE",
                    "reason": (
                        "Policy evidence and conformal verification agree"
                    )
                }

            return {
                "decision": "HUMAN_REVIEW",
                "action": "MANUAL_REVIEW",
                "reason": "Spam classification is not statistically confirmed"
            }

        # Gate 1 + Gate 2: Legitimate
        if policy_decision == "LEGITIMATE":

            if prediction_set == {"legitimate"}:

                return {
                    "decision": "LEGITIMATE",
                    "action": "KEEP",
                    "reason": (
                        "Policy and conformal verification support legitimate"
                    )
                }

            return {
                "decision": "HUMAN_REVIEW",
                "action": "MANUAL_REVIEW",
                "reason": "Legitimate classification is uncertain"
            }

        return {
            "decision": "HUMAN_REVIEW",
            "action": "MANUAL_REVIEW",
            "reason": "Unknown policy decision"
        }
