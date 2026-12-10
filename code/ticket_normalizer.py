import json
import re
from pathlib import Path
from datetime import datetime, timezone


# 실제 분석에 꼭 필요한 최소 필수 필드만 검사
CORE_REQUIRED_FIELDS = {
    "ticket_id",
    "subject",
    "body",
}

# "normal"이 들어오면 코드 내부 표준인 "legitimate"로 자동 매핑
LABEL_ALIASES = {
    "normal": "legitimate",
    "legitimate": "legitimate",
    "spam": "spam",
}


def normalize_text(value):
    if value is None:
        return ""
    if not isinstance(value, str):
        raise ValueError("텍스트 필드는 문자열이어야 합니다.")

    value = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", " ", value)
    value = re.sub(r"\s+", " ", value)
    return value.strip()


def validate_ticket(ticket):
    if not isinstance(ticket, dict):
        raise ValueError("각 티켓은 JSON object여야 합니다.")

    missing = CORE_REQUIRED_FIELDS - set(ticket.keys())
    if missing:
        raise ValueError(f"필수 필드 누락: {sorted(missing)}")

    if not isinstance(ticket["ticket_id"], str) or not ticket["ticket_id"].strip():
        raise ValueError("ticket_id는 비어 있지 않은 문자열이어야 합니다.")

    if "label" in ticket and ticket["label"] is not None:
        raw_label = str(ticket["label"]).strip().lower()
        if raw_label not in LABEL_ALIASES:
            raise ValueError(f"잘못된 label: {ticket['label']}")

    for field in ("subject", "body"):
        if ticket.get(field) is not None and not isinstance(ticket[field], str):
            raise ValueError(f"{field}는 문자열이어야 합니다.")


def normalize_ticket(ticket):
    validate_ticket(ticket)
    normalized = dict(ticket)

    normalized["subject"] = normalize_text(ticket.get("subject"))
    normalized["body"] = normalize_text(ticket.get("body"))
    normalized["search_text"] = (normalized["subject"] + " " + normalized["body"]).lower()

    # "normal" -> "legitimate" 자동 통일
    if "label" in normalized and normalized["label"] is not None:
        normalized["label"] = LABEL_ALIASES[str(normalized["label"]).strip().lower()]

    # 원본 데이터에 없는 메타데이터 필드는 기본값으로 자동 보완
    normalized.setdefault("channel", "queue")
    normalized.setdefault("created_at", datetime.now(timezone.utc).isoformat())
    normalized.setdefault("source", "dataset")
    normalized.setdefault("cluster_id", None)
    normalized.setdefault("cluster_type", normalized.get("label", "unknown"))
    normalized.setdefault("related_cluster_id", None)
    if not isinstance(normalized.get("planted_markers"), dict):
        normalized["planted_markers"] = {}

    return normalized


def load_tickets(file_path):
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(path)

    with path.open("r", encoding="utf-8") as f:
        data = json.load(f)

    if isinstance(data, dict):
        data = data.get("tickets")

    if not isinstance(data, list):
        raise ValueError("JSON은 배열 또는 {'tickets': [...]} 형식이어야 합니다.")

    tickets = []
    seen_ids = set()

    for item in data:
        ticket = normalize_ticket(item)
        ticket_id = ticket["ticket_id"]
        if ticket_id in seen_ids:
            raise ValueError(f"중복 ticket_id: {ticket_id}")
        seen_ids.add(ticket_id)
        tickets.append(ticket)

    return tickets