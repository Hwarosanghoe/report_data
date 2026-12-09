import os
import json
import re

# 1. 경로 설정
# 현재 스크립트: C:\hackertone\report_data\code\build_sample.py
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
PROJECT_ROOT = os.path.dirname(CURRENT_DIR)  # C:\hackertone\report_data

# 원본 데이터셋 경로
RAW_DATA_DIR = os.path.join(PROJECT_ROOT, "dataset")  # C:\hackertone\report_data\dataset

# 출력 경로 (팀원 계획서 폴더 구조 반영)
DEV_DIR = os.path.join(PROJECT_ROOT, "data", "dev")
POOL_DIR = os.path.join(PROJECT_ROOT, "data", "post_pool")

os.makedirs(DEV_DIR, exist_ok=True)
os.makedirs(POOL_DIR, exist_ok=True)

# 원본 데이터 로드
normal_path = os.path.join(RAW_DATA_DIR, "normal_tickets.json")
spam_path = os.path.join(RAW_DATA_DIR, "spam_tickets.json")

normal_raw = []
spam_raw = []

if os.path.exists(normal_path):
    with open(normal_path, "r", encoding="utf-8") as f:
        normal_raw = json.load(f)
    print(f"✅ 정상 원본 데이터 로드 완료: {len(normal_raw)}건")
else:
    print(f"⚠️ 원본 정상 데이터를 찾지 못해 기본 샘플로 대체합니다: {normal_path}")

if os.path.exists(spam_path):
    with open(spam_path, "r", encoding="utf-8") as f:
        spam_raw = json.load(f)
    print(f"✅ 스팸 원본 데이터 로드 완료: {len(spam_raw)}건")
else:
    print(f"⚠️ 원본 스팸 데이터를 찾지 못해 기본 샘플로 대체합니다: {spam_path}")

# 우선순위 3단계 매핑 규칙
PRIORITY_MAP = {
    "critical": "high",
    "high": "high",
    "medium": "medium",
    "low": "low",
    "very low": "low"
}

def clean_spam_to_post(text: str) -> str:
    """이메일 헤더/서명/수신거부 문구 제거 및 서비스 게시글 형태로 정제"""
    text = re.sub(r"^Subject:.*?\n", "", text, flags=re.IGNORECASE)
    text = re.sub(
        r"unsubscribe.*|click here to remove.*|this email can not be considered spam.*",
        "",
        text,
        flags=re.IGNORECASE | re.DOTALL
    )
    return text.strip()[:450]

dev_batch = []
post_pool = []

# ==============================================================================
# [1] 장애 묶음 샘플 1개 (INC-01: 로그인 포털 접속 불가 장애 - 4건)
# ==============================================================================
incident_samples = [
    ("Login portal completely down (ERR-50213)", "I cannot access my account since 09:00 AM. Getting ERR-50213 on v2.3.1."),
    ("Centralized auth page not loading", "Multiple team members are blocked from signing in. Error code ERR-50213 keeps popping up on v2.3.1."),
    ("Unable to sign in - server timeout", "Tried Chrome and Safari, but login fails with ERR-50213. Is the auth server down?"),
    ("Account login outage reported", "Our dashboard login is unresponsive right now (v2.3.1, ERR-50213). Please check urgently.")
]

for idx, (subj, body) in enumerate(incident_samples, 1):
    dev_batch.append({
        "ticket_id": f"TCK-INC-{idx:03d}",
        "channel": "queue",
        "subject": subj,
        "body": body,
        "created_at": f"2026-12-09T09:{10+idx:02d}:00Z",
        "label": "normal",
        "source": "ticket",
        "cluster_id": "INC-01",
        "cluster_type": "incident",
        "related_cluster_id": None,
        "planted_markers": {"error_code": "ERR-50213", "version": "v2.3.1"},
        "obfuscation": [],
        "reported": True,
        "type": "Incident",
        "queue": "Technical Support",
        "priority": "high",
        "ground_truth_answer": "We are aware of the login outage (ERR-50213) and working on a fix."
    })

# ==============================================================================
# [2] 어뷰징 캠페인 샘플 1개 (CMP-01: 암호화폐/투자 유도 캠페인 - 큐 3건 + 풀 2건)
# ==============================================================================
campaign_texts = [
    # 처리 큐(신고됨) 3건
    ("queue", True, "Boost your passive income fast", "Join our VIP trading group! Contact us on Wh@tsApp now and use code ref 8k2q for bonus.", ["leet", "case_symbol"]),
    ("queue", True, "Exclusive crypto signal alert", "Don't miss 300% returns. Message W h a t s A p p support with R.E.F-8K2Q or visit bit.ly/vip-crypto.", ["spacing", "case_symbol"]),
    ("queue", True, "Guaranteed daily profit strategy", "Limited slots open! Reach out via whats-app and enter REF-8K2Q at bit.ly/vip-crypto.", ["hyphen"]),
    # 게시글 풀(미신고 글) 2건
    ("post_pool", False, "Best investment tips for beginners", "I made $5,000 this week! Add me on Wh@tsApp and apply ref 8k2q to get started.", ["leet", "case_symbol"]),
    ("post_pool", False, "Free financial mentorship group", "Looking for serious learners. Ping W h a t s A p p or check bit.ly/vip-crypto today.", ["spacing"])
]

for idx, (channel, reported, subj, body, obf) in enumerate(campaign_texts, 1):
    record = {
        "ticket_id": f"TCK-CMP-{idx:03d}",
        "channel": channel,
        "subject": subj,
        "body": body,
        "created_at": f"2026-12-09T08:{20+idx:02d}:00Z",
        "label": "spam",
        "source": "spam_email",
        "cluster_id": "CMP-01",
        "cluster_type": "abuse_campaign",
        "related_cluster_id": None,
        "planted_markers": {"referral_code": "REF-8K2Q", "link": "bit.ly/vip-crypto", "contact": "whatsapp"},
        "obfuscation": obf,
        "reported": reported,
        "type": None,
        "queue": None,
        "priority": None,
        "ground_truth_answer": None
    }
    if channel == "queue":
        dev_batch.append(record)
    else:
        post_pool.append(record)

# ==============================================================================
# [3] 일반 배경 티켓(단독 정상 문의) + 게시글 풀(정상 글) 3건씩 추가
# ==============================================================================
fallback_normals = [
    {"subject": "Feature request: Dark mode", "body": "Would love to see a dark mode option in the dashboard settings.", "type": "Request", "queue": "Product Support", "priority": "low", "answer": "Thank you for your feedback!"},
    {"subject": "API documentation clarification", "body": "Could you clarify the rate limits for the v2 webhook endpoint?", "type": "Request", "queue": "Technical Support", "priority": "medium", "answer": "Our v2 webhook limit is 100 req/min."},
    {"subject": "Export report to CSV", "body": "How can I export monthly analytics data into a CSV spreadsheet?", "type": "Request", "queue": "Customer Service", "priority": "low", "answer": "Go to Reports > Export > CSV."}
]

source_normals = normal_raw[:6] if len(normal_raw) >= 6 else (fallback_normals * 2)

for idx, item in enumerate(source_normals[:3], 1):
    raw_prio = str(item.get("priority", "medium")).lower()
    dev_batch.append({
        "ticket_id": f"TCK-NORM-{idx:03d}",
        "channel": "queue",
        "subject": item.get("subject", "General Inquiry"),
        "body": str(item.get("body", ""))[:450],
        "created_at": f"2026-12-09T10:{idx:02d}:00Z",
        "label": "normal",
        "source": "ticket",
        "cluster_id": None,
        "cluster_type": None,
        "related_cluster_id": None,
        "planted_markers": {},
        "obfuscation": [],
        "reported": True,
        "type": item.get("type", "Request"),
        "queue": item.get("queue", "Technical Support"),
        "priority": PRIORITY_MAP.get(raw_prio, "medium"),
        "ground_truth_answer": item.get("answer") or item.get("ground_truth_answer")
    })

for idx, item in enumerate(source_normals[3:6], 1):
    post_pool.append({
        "ticket_id": f"POST-NORM-{idx:03d}",
        "channel": "post_pool",
        "subject": item.get("subject", "Community Post"),
        "body": str(item.get("body", ""))[:450],
        "created_at": f"2026-12-09T07:{idx:02d}:00Z",
        "label": "normal",
        "source": "ticket",
        "cluster_id": None,
        "cluster_type": None,
        "related_cluster_id": None,
        "planted_markers": {},
        "obfuscation": [],
        "reported": False,
        "type": item.get("type", "Request"),
        "queue": item.get("queue", "Technical Support"),
        "priority": "low",
        "ground_truth_answer": None
    })

# ==============================================================================
# [4] JSONL 저장 (한 줄에 1건)
# ==============================================================================
dev_file = os.path.join(DEV_DIR, "sample_batch.jsonl")
pool_file = os.path.join(POOL_DIR, "posts.jsonl")

with open(dev_file, "w", encoding="utf-8") as f:
    for row in dev_batch:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

with open(pool_file, "w", encoding="utf-8") as f:
    for row in post_pool:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")

print(f"\n✅ [12/9 중간 점검용 샘플 생성 완료]")
print(f" - 처리 큐 샘플 ({len(dev_batch)}건): {dev_file}")
print(f" - 게시글 풀 샘플 ({len(post_pool)}건): {pool_file}")