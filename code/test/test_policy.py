
import unittest

from policy_engine import PolicyEngine


class TestPolicyEngine(unittest.TestCase):

    def setUp(self):
        self.engine = PolicyEngine()

    def ticket(self, subject, body):
        return {
            "subject": subject,
            "body": body
        }

    def test_obfuscation_with_cta(self):

        ticket = self.ticket(
            "Special offer",
            "Buy now: vl@gra https://example.com"
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "SPAM"
        )

    def test_spam_without_cta(self):

        ticket = self.ticket(
            "Question about Viagra",
            "I want to understand the medication."
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "HUMAN_REVIEW"
        )

    def test_empty_body(self):

        ticket = self.ticket(
            "Question",
            ""
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "HUMAN_REVIEW"
        )

    def test_encoding_corruption(self):

        ticket = self.ticket(
            "Message",
            "???????????????"
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "HUMAN_REVIEW"
        )

    def test_phishing_escalation(self):

        ticket = self.ticket(
            "Official bank security",
            "Verify your password and confirm your credentials."
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "SECURITY_ESCALATION"
        )

    def test_hybrid_context(self):

        ticket = self.ticket(
            "Research paper",
            "Please explain this research paper. "
            "Viagra buy now https://example.com"
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "HUMAN_REVIEW"
        )

    def test_legitimate_ticket(self):

        ticket = self.ticket(
            "Order status",
            "Could you help me check my order status?"
        )

        result = self.engine.analyze(ticket)

        self.assertEqual(
            result["policy_decision"],
            "LEGITIMATE"
        )


if __name__ == "__main__":
    unittest.main()
