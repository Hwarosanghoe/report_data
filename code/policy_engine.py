import json
import os
from pathlib import Path
from openai import OpenAI


class PolicyEngine:
    def __init__(self, policy_path="spam_policy.md", model="gpt-4o-mini"):
        if not policy_path:
            raise ValueError("policy_path가 지정되지 않았습니다.")

        self.policy_file = Path(policy_path)
        if not self.policy_file.exists():
            raise FileNotFoundError(f"정책 파일을 찾을 수 없습니다: {self.policy_file}")

        self.policy_text = self.policy_file.read_text(encoding="utf-8")
        self.model = model

        api_key = os.environ.get("OPENAI_API_KEY")
        if not api_key:
            raise EnvironmentError("OPENAI_API_KEY 환경변수가 설정되어 있지 않습니다.")
        self.client = OpenAI(api_key=api_key)

    @staticmethod
    def _is_encoding_corrupted(body: str):
        """1차 안전장치: 빈 본문이나 심각한 인코딩 깨짐은 LLM 비용 없이 즉시 HUMAN_REVIEW로 보호"""
        if not body or not body.strip():
            return True, "Empty message body (Policy Negative Constraint)"

        replacement_count = body.count("\ufffd")
        suspicious_count = body.count("?")

        if replacement_count >= 2:
            return True, "Unicode replacement characters detected (Policy Negative Constraint)"

        if len(body) >= 10 and (suspicious_count / len(body)) > 0.3:
            return True, "Possible encoding corruption detected (Policy Negative Constraint)"

        return False, None

    def analyze(self, ticket: dict) -> dict:
        subject = ticket.get("subject", "")
        body = ticket.get("body", "")

        # 1. 인코딩 깨짐 및 빈 본문 사전 보호 (절대 스팸 자동 삭제 금지)
        corrupted, corruption_reason = self._is_encoding_corrupted(body)
        if corrupted:
            return {
                "policy_decision": "HUMAN_REVIEW",
                "spam_score": 0.5,
                "matched_rule": "Negative Constraint: Corrupted/Empty Text",
                "reason": f"인코딩 깨짐 또는 빈 본문으로 자동 삭제를 보류합니다. ({corruption_reason})"
            }

        # 2. spam_policy.md 기반 LLM 판별
        system_prompt = f"""
You are a strict Customer Support (CS) Ticket Triage Agent.
Classify the incoming English ticket strictly according to the policy document below.

--- POLICY DOCUMENT ({self.policy_file.name}) ---
{self.policy_text}
------------------------------------------------

Rules for output:
1. "policy_decision": Choose strictly one of ["SPAM", "LEGITIMATE", "HUMAN_REVIEW", "SECURITY_ESCALATION"].
   - Never classify corrupted text or mixed legitimate+spam (hybrid/Bayesian poisoning) tickets as SPAM; route them to HUMAN_REVIEW.
   - Route credential theft, payment/account phishing, or service impersonation to SECURITY_ESCALATION.
2. "spam_score": A float between 0.0 and 1.0 representing spam likelihood (0.0 = definitely legitimate, 1.0 = definitely spam, ~0.5 = ambiguous/hybrid).
3. "matched_rule": Quote the exact section or rule title from the policy document.
4. "reason": Write a concise 1-sentence explanation in Korean for the human operator.

Return ONLY a valid JSON object.
"""
        user_prompt = f"Subject: {subject}\nBody: {body}"

        response = self.client.chat.completions.create(
            model=self.model,
            temperature=0.0,  # Configuration Shift 방지를 위해 온도 0 고정
            response_format={"type": "json_object"},
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        )

        raw = json.loads(response.choices[0].message.content)

        decision = raw.get("policy_decision", "HUMAN_REVIEW")
        if decision not in ("SPAM", "LEGITIMATE", "HUMAN_REVIEW", "SECURITY_ESCALATION"):
            decision = "HUMAN_REVIEW"

        spam_score = float(raw.get("spam_score", 0.5))
        spam_score = max(0.0, min(1.0, spam_score))

        return {
            "policy_decision": decision,
            "spam_score": round(spam_score, 4),
            "matched_rule": raw.get("matched_rule", "Unspecified Policy Rule"),
            "reason": raw.get("reason", "정책 기준에 따른 분류 완료")
        }