
import argparse
import json

from ticket_normalizer import load_tickets


def safe_divide(a, b):
    return a / b if b else 0.0


def evaluate_results(tickets, results):

    labels = {
        ticket["ticket_id"]: ticket.get("label")
        for ticket in tickets
    }

    valid_results = [
        result for result in results
        if labels.get(result["ticket_id"]) in (
            "spam", "legitimate"
        )
    ]

    if not valid_results:
        raise ValueError("평가 가능한 정답 라벨이 없습니다.")

    tp = fp = tn = fn = 0

    review_count = 0
    security_count = 0

    automatic_count = 0
    automatic_errors = 0

    for result in valid_results:

        actual = labels[result["ticket_id"]]
        predicted = result["decision"]

        if predicted == "SECURITY_ESCALATION":
            security_count += 1
            continue

        if predicted == "HUMAN_REVIEW":
            review_count += 1
            continue

        automatic_count += 1

        if predicted == "SPAM":

            if actual == "spam":
                tp += 1
            else:
                fp += 1
                automatic_errors += 1

        elif predicted == "LEGITIMATE":

            if actual == "legitimate":
                tn += 1
            else:
                fn += 1
                automatic_errors += 1

    total = len(valid_results)

    precision = safe_divide(tp, tp + fp)
    recall = safe_divide(tp, tp + fn)

    fpr = safe_divide(fp, fp + tn)

    f1 = safe_divide(
        2 * precision * recall,
        precision + recall
    )

    coverage = safe_divide(
        automatic_count,
        total
    )

    selective_risk = safe_divide(
        automatic_errors,
        automatic_count
    )

    report = {
        "total": total,
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "HUMAN_REVIEW": review_count,
        "SECURITY_ESCALATION": security_count,
        "precision": round(precision, 4),
        "recall": round(recall, 4),
        "FPR": round(fpr, 4),
        "F1": round(f1, 4),
        "coverage": round(coverage, 4),
        "selective_risk": round(selective_risk, 4)
    }

    print("\n===== EVALUATION REPORT =====")

    for key, value in report.items():
        print(f"{key}: {value}")

    return report


def main():

    parser = argparse.ArgumentParser()

    parser.add_argument(
        "--input",
        required=True
    )

    parser.add_argument(
        "--results",
        required=True
    )

    args = parser.parse_args()

    tickets = load_tickets(args.input)

    with open(
        args.results,
        "r",
        encoding="utf-8"
    ) as f:

        results = json.load(f)["results"]

    evaluate_results(tickets, results)


if __name__ == "__main__":
    main()
