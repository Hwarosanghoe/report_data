
import argparse
from collections import Counter

from code.ticket_normalizer import load_tickets


def evaluate_results(tickets, results):

    labels = {
        ticket["ticket_id"]: ticket.get("label")
        for ticket in tickets
    }

    evaluated = [
        result for result in results
        if labels.get(result["ticket_id"]) in ("spam", "legitimate")
    ]

    if not evaluated:
        raise ValueError("평가 가능한 정답 라벨이 없습니다.")

    tp = fp = tn = fn = 0
    reviewed = 0
    automatic_errors = 0
    automatic_count = 0

    for result in evaluated:

        actual = labels[result["ticket_id"]]
        predicted = result["decision"]

        if predicted == "REVIEW":
            reviewed += 1
            continue

        automatic_count += 1

        if predicted == actual:
            if actual == "spam":
                tp += 1
            else:
                tn += 1
        else:
            automatic_errors += 1

            if predicted == "SPAM":
                fp += 1
            else:
                fn += 1

    total = len(evaluated)

    precision = tp / (tp + fp) if tp + fp else 0
    recall = tp / (tp + fn) if tp + fn else 0
    fpr = fp / (fp + tn) if fp + tn else 0

    f1 = (
        2 * precision * recall / (precision + recall)
        if precision + recall else 0
    )

    coverage = automatic_count / total

    selective_risk = (
        automatic_errors / automatic_count
        if automatic_count else 0
    )

    report = {
        "total": total,
        "TP": tp,
        "FP": fp,
        "TN": tn,
        "FN": fn,
        "REVIEW": reviewed,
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

    import json

    with open(args.results, "r", encoding="utf-8") as f:
        results = json.load(f)["results"]

    evaluate_results(tickets, results)


if __name__ == "__main__":
    main()
