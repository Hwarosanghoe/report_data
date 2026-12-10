
import json
from pathlib import Path
from datetime import datetime, timezone


class AuditLogger:

    def __init__(self, output_path):

        self.output_path = Path(output_path)

        self.output_path.parent.mkdir(
            parents=True,
            exist_ok=True
        )

        self.audit_path = self.output_path.with_name(
            self.output_path.stem + "_audit.jsonl"
        )

    def log(self, result):

        record = {
            "timestamp": datetime.now(
                timezone.utc
            ).isoformat(),
            **result
        }

        with self.audit_path.open(
            "a",
            encoding="utf-8"
        ) as f:

            f.write(
                json.dumps(
                    record,
                    ensure_ascii=False
                ) + "\n"
            )

    def save_json(self, results):

        output = {
            "generated_at": datetime.now(
                timezone.utc
            ).isoformat(),
            "total_tickets": len(results),
            "results": results
        }

        with self.output_path.open(
            "w",
            encoding="utf-8"
        ) as f:

            json.dump(
                output,
                f,
                ensure_ascii=False,
                indent=2
            )

        return self.output_path
