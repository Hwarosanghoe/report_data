import argparse
from pathlib import Path

from ticket_normalizer import load_tickets
from policy_engine import PolicyEngine
from conformal_verifier import ConformalVerifier
from decision_engine import DecisionEngine
from audit_logger import AuditLogger


def run_pipeline(
    input_path,
    calibration_path,
    output_path,
    policy_path="spam_policy.md",
    alpha=0.1
):
    print("\n===== DUAL-GATE TICKET TRIAGE =====")

    # 1. Load data
    print("\n[1/5] Loading tickets...")
    tickets = load_tickets(input_path)
    calibration_tickets = load_tickets(calibration_path)

    print(f"Input: {len(tickets)}")
    print(f"Calibration: {len(calibration_tickets)}")

    # 2. Load policy
    print(f"\n[2/5] Initializing policy engine ({policy_path})...")
    policy_engine = PolicyEngine(policy_path=policy_path)

    # 3. Calibration
    print("\n[3/5] Fitting conformal verifier...")
    verifier = ConformalVerifier(
        alpha=alpha,
        min_calibration=10
    )
    verifier.fit(calibration_tickets, policy_engine)

    decision_engine = DecisionEngine()
    logger = AuditLogger(output_path)
    results = []

    # 4. Ticket verification
    print("\n[4/5] Verifying tickets...")
    for ticket in tickets:
        policy_result = policy_engine.analyze(ticket)
        policy_decision = policy_result["policy_decision"]
        conformal_result = None

        # Security and human-review tickets bypass binary conformal classification.
        if policy_decision in ("SPAM", "LEGITIMATE"):
            spam_score = policy_result["spam_score"]
            conformal_result = verifier.predict(spam_score)

        final_result = decision_engine.decide(policy_result, conformal_result)

        result = {
            "ticket_id": ticket["ticket_id"],
            "policy_result": policy_result,
            "conformal_result": conformal_result,
            "decision": final_result["decision"],
            "action": final_result["action"],
            "reason": final_result["reason"]
        }

        results.append(result)
        logger.log(result)
        print(f"{ticket['ticket_id']} -> {final_result['decision']} (score={policy_result['spam_score']})")

    # 5. Save results
    print("\n[5/5] Saving results...")
    logger.save_json(results)

    counts = {}
    for result in results:
        decision = result["decision"]
        counts[decision] = counts.get(decision, 0) + 1

    print("\n===== FINAL SUMMARY =====")
    for decision, count in sorted(counts.items()):
        print(f"{decision}: {count}")

    print(f"\nOutput: {Path(output_path)}")
    print(f"Audit: {logger.audit_path}")

    return results


def main():
    parser = argparse.ArgumentParser(description="Dual-Gate CS Ticket Triage Agent")
    parser.add_argument("--input", required=True)
    parser.add_argument("--calibration", required=True)
    parser.add_argument("--output", default="data/output/verified_tickets.json")
    parser.add_argument("--policy", default="spam_policy.md")
    parser.add_argument("--alpha", type=float, default=0.1)

    args = parser.parse_args()

    run_pipeline(
        input_path=args.input,
        calibration_path=args.calibration,
        output_path=args.output,
        policy_path=args.policy,
        alpha=args.alpha
    )


if __name__ == "__main__":
    main()