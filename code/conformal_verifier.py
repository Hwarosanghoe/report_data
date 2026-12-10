
from collections import defaultdict


class CalibrationError(Exception):
    pass


class ConformalVerifier:

    def __init__(self, alpha=0.1, min_calibration=10):

        if not 0 < alpha < 1:
            raise ValueError("alpha는 0과 1 사이여야 합니다.")

        self.alpha = alpha
        self.min_calibration = min_calibration

        self.calibration_scores = defaultdict(list)

    @staticmethod
    def get_nonconformity(spam_score, label):

        if not 0 <= spam_score <= 1:
            raise ValueError("spam_score는 0~1이어야 합니다.")

        if label == "spam":
            return 1.0 - spam_score

        if label == "legitimate":
            return spam_score

        raise CalibrationError(f"지원하지 않는 label: {label}")

    def fit(self, calibration_tickets, policy_engine):

        self.calibration_scores.clear()

        for ticket in calibration_tickets:

            label = ticket.get("label")

            if label not in ("spam", "legitimate"):
                raise CalibrationError(
                    f"잘못된 Calibration label: "
                    f"{ticket.get('ticket_id')}"
                )

            policy_result = policy_engine.analyze(ticket)

            # 정책적으로 REVIEW 또는 SECURITY인 티켓은
            # 이진 Calibration에 포함하지 않는다.
            if policy_result["policy_decision"] != (
                "SPAM" if label == "spam" else "LEGITIMATE"
            ):
                continue

            score = policy_result.get("spam_score")

            # 이전 policy_engine 호환 및 점수 범위 검증
            if score is None:
                score = (
                    1.0 if policy_result["policy_decision"] == "SPAM"
                    else 0.0
                )

            nonconformity = self.get_nonconformity(
                score,
                label
            )

            self.calibration_scores[label].append(
                nonconformity
            )

        for label in ("spam", "legitimate"):

            count = len(self.calibration_scores[label])

            if count < self.min_calibration:
                raise CalibrationError(
                    f"{label} 유효 Calibration 데이터 부족: "
                    f"{count}개. 최소 {self.min_calibration}개 필요. "
                    "정책에 의해 제외된 샘플도 확인하세요."
                )

        return self

    def predict(self, spam_score):

        if not self.calibration_scores:
            raise CalibrationError("먼저 fit()을 실행해야 합니다.")

        p_values = {}
        prediction_set = []

        for label in ("spam", "legitimate"):

            test_score = self.get_nonconformity(
                spam_score,
                label
            )

            scores = self.calibration_scores[label]

            count = sum(
                score >= test_score
                for score in scores
            )

            p_value = (
                count + 1
            ) / (
                len(scores) + 1
            )

            p_values[label] = round(p_value, 6)

            if p_value > self.alpha:
                prediction_set.append(label)

        if len(prediction_set) == 0:
            status = "EMPTY_SET"
        elif len(prediction_set) == 1:
            status = "SINGLE_CLASS"
        else:
            status = "AMBIGUOUS"

        return {
            "prediction_set": prediction_set,
            "p_values": p_values,
            "alpha": self.alpha,
            "status": status
        }
