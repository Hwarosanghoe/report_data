
import unittest

from policy_engine import PolicyEngine
from conformal_verifier import (
    ConformalVerifier,
    CalibrationError
)
from decision_engine import DecisionEngine


class TestPipeline(unittest.TestCase):

    def setUp(self):

        self.policy = PolicyEngine()

        self.verifier = ConformalVerifier(
            alpha=0.1,
            min_calibration=10
        )

        self.decision = DecisionEngine()

    def test_calibration_required(self):

        with self.assertRaises(CalibrationError):
            self.verifier.predict(0.9)

    def test_conformal_calibration(self):

        calibration = []

        for i in range(20):

            calibration.append({
                "ticket_id": f"SPAM-{i}",
                "label": "spam",
                "subject": "Exclusive Viagra offer",
                "body": "Buy now https://example.com"
            })

            calibration.append({
                "ticket_id": f"LEGIT-{i}",
                "label": "legitimate",
                "subject": "Order status",
                "body": "Please check my order status."
            })

        self.verifier.fit(
            calibration,
            self.policy
        )

        result = self.verifier.predict(1.0)

        self.assertEqual(
            result["prediction_set"],
            ["spam"]
        )

    def test_spam_decision(self):

        policy_result = {
            "policy_decision": "SPAM",
            "reason": "Strong spam evidence",
            "matched_rules": 2
        }

        conformal_result = {
            "prediction_set": ["spam"]
        }

        result = self.decision.decide(
            policy_result,
            conformal_result
        )

        self.assertEqual(
            result["decision"],
            "SPAM"
        )

    def test_security_priority(self):

        policy_result = {
            "policy_decision": "SECURITY_ESCALATION",
            "reason": "Credential theft"
        }

        result = self.decision.decide(
            policy_result,
            None
        )

        self.assertEqual(
            result["decision"],
            "SECURITY_ESCALATION"
        )

    def test_human_review_priority(self):

        policy_result = {
            "policy_decision": "HUMAN_REVIEW",
            "reason": "Hybrid context"
        }

        conformal_result = {
            "prediction_set": ["spam"]
        }

        result = self.decision.decide(
            policy_result,
            conformal_result
        )

        self.assertEqual(
            result["decision"],
            "HUMAN_REVIEW"
        )

    def test_empty_prediction_set(self):

        policy_result = {
            "policy_decision": "SPAM",
            "reason": "Spam evidence"
        }

        conformal_result = {
            "prediction_set": []
        }

        result = self.decision.decide(
            policy_result,
            conformal_result
        )

        self.assertEqual(
            result["decision"],
            "HUMAN_REVIEW"
        )


if __name__ == "__main__":
    unittest.main()
