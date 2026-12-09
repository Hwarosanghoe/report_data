# 🛡️ Policy-Driven & Statistically Verified CS Ticket Triage Agent

> **해커톤 트랙 02: AI 에이전트로 서비스 운영 업무 개선하기**  
> 영문 운영 매뉴얼(`spam_policy.md`) 기반의 **정책 통제(Policy-as-Code)**와 **임베딩 유사도 역검증(Statistical Audit)**을 결합하여, 명확한 스팸은 자동 격리하고 정상 고객 문의 유실(오탐)은 구조적으로 방어하는 고객 문의(CS) 분류 에이전트입니다.

---

## 1. 프로젝트 배경 및 핵심 아키텍처

실제 IT 서비스의 CS 운영 현장에서 단순 키워드 필터나 단일 LLM 프롬프트만으로는 **① 난독화 및 문맥 혼합 우회 공격(Bayesian Poisoning)**과 **② 인코딩 오류(`???`) 등 비정형 정상 문의의 오탐 삭제** 문제를 동시에 해결하기 어렵습니다.

이를 해결하기 위해 본 프로젝트는 **이중 검증(Dual-Gate) 파이프라인**을 구축합니다.

```text
[인입 영문 티켓 (JSON)]
       │
       ▼
┌──────────────────────────────────────────────────────────┐
│ Gate 1: 정책 기반 1차 문맥 분류 (LLM + spam_policy.md)    │
│  - 영문 운영 매뉴얼(.md) 기반 의도(CTA) 및 금지 조항 대조  │
│  - 인코딩 깨짐(???) 및 혼합 문맥의 임의 스팸 삭제 금지    │
└──────┬───────────────────────────────────────────────────┘
       │ 1차 판정 결과 (SPAM / NORMAL / SECURITY / REVIEW)
       ▼
┌──────────────────────────────────────────────────────────┐
│ Gate 2: 임베딩 유사도 사후 검증 (Statistical Audit)        │
│  - 정상 티켓 군집(Centroid) 대비 코사인 유사도 분포 대조   │
│  - [충돌 감지] SPAM 판정 + 높은 정상 유사도 → 기권(Abstain) │
└──────┬───────────────────────────────────────────────────┘
       │
       ├──▶ [명확한 광고/난독화 스팸] ──▶ Abuse Filter (자동 격리)
       ├──▶ [피싱/계정 탈취 위협]    ──▶ Security Escalation (보안팀 즉각 이관)
       ├──▶ [경계선/인코딩 오류/혼합] ──▶ Human Review (1줄 한국어 요약과 함께 사람 검수)
       └──▶ [검증된 정상 고객 문의]   ──▶ 담당 부서(Billing, Tech 등) 자동 배정
```

---

## 2. 데이터 전략 및 벤치마크 데이터셋 구축 (`Data Strategy`)

모델 학습이 아닌 **에이전트 검증 및 감사(Benchmarking & Auditing)**를 목적으로, 보유한 3종의 원천 데이터를 역할별로 분리하고 실무 운영 장애·공격 패턴(TTP)에 근거한 **5가지 유형의 합성 데이터(Synthetic Data)**를 설계했습니다.

### ① 보유 원천 데이터 활용 방식
* **일반 정상 티켓 (`Normal`):** 정상 문의의 통계적 기준점(Centroid) 및 임계값($\hat{\lambda}$) 산출용 캘리브레이션 데이터
* **일반 스팸 티켓 (`Spam`):** `spam_policy.md` 제1조 기반 1차 자동 격리 정확도 및 공수 절감 측정용 데이터
* **고난도 혼합 티켓 (`Hybrid`):** 정상 문맥과 악성 요소가 결합된 경계선 케이스로, 이중 검증 및 `Human Review` 라우팅 검증용 핵심 데이터

### ② 실무 근거 기반 5대 합성 데이터 유형
단순 무작위 텍스트 혼합을 배제하고, 현업 CS 인입 채널에서 실제로 발생하는 5가지 시나리오를 기준으로 평가 데이터를 생성합니다.

| 유형 (권장 비율) | 데이터 구성 방식 | 실무 발생 근거 (Real-World Rationale) | 파이프라인 검증 목표 |
| :--- | :--- | :--- | :--- |
| **Type 1. 순수 정상 문의**<br>(40%) | 결제 오류, 환불, 계정 설정 등 기존 정상 티켓 원형 유지 | 일상적인 CS 인입 물량의 대다수를 차지하는 기준 데이터 | 정상 군집 형성 및 기본 담당 부서 배정 정확도 검증 |
| **Type 2. 기술적 노이즈 정상 문의**<br>(15%) | 본문 일부 인코딩 깨짐(`???`, `ï»¿`), `Fwd:` 전달 헤더, 빈 본문+첨부 언급 | Mac↔Windows 간 인코딩 충돌, 다국어 입력, 모바일 전송 오류 등 **현업에서 매일 발생하는 비정형 정상 문의** | **오탐(False Positive) 방어:** 스팸으로 오인 삭제하지 않고 `Human Review`로 안전하게 이관하는지 검증 |
| **Type 3. 일반 난독화 스팸**<br>(20%) | 특수문자 삽입(`v.l.@.g.r.a`), 유사 문자 치환(`Wh@tsApp`), 공백 분리(`m o r t g a g e`) | 키워드 필터 우회를 위해 스패머가 가장 흔히 쓰는 자동화 봇 패턴 | `.md` 제1조 규칙에 따라 운영자 개입 없이 **100% 자동 격리(`Abuse Filter`)** 검증 |
| **Type 4. 문맥 위장형 하이브리드**<br>(15%) | **정상 CS 문의(인보이스 재발급 등) 3~5줄** + 하단 서명란에 **외부 단축 URL/광고** 결합 | 정상 티켓처럼 위장해 필터를 뚫는 **베이지안 중독(Bayesian Poisoning)** 및 스레드 하이재킹 패턴 | **이중 검증 핵심:** 앞문맥에 속지 않고 하단 CTA 또는 통계적 유사도 충돌을 잡아내 `Human Review`로 격리 |
| **Type 5. 서비스/결제 사칭 피싱**<br>(10%) | Stripe, PayPal, 은행 또는 당사를 사칭해 *"24시간 내 계정/카드 재인증"* 유도 | 고객 자산을 탈취하는 **고위험 보안 위협**으로 일반 스팸함에 묻히면 피해 직결 | 단순 스팸 격리가 아닌 **`Security Escalation`**으로 분리해 보안팀에 즉시 경보 |

### ③ 표준 JSON 데이터 스키마
팀 전체의 일관된 벤치마킹과 사후 감사를 위해 기존 스키마를 유지하며 `queue`, `obfuscation`, `planted_markers` 필드를 통해 에이전트의 판단 근거를 채점합니다.

```json
{
  "ticket_id": "TCK-SPAM-031",
  "channel": "queue",
  "subject": "Exclusive offer for you",
  "body": "... contact us on Wh@tsApp ... use code ref 8k2q",
  "created_at": "2026-12-01T02:14:00Z",
  "label": "spam",
  "source": "spam_email",
  "cluster_id": "CMP-03",
  "cluster_type": "abuse_campaign",
  "related_cluster_id": null,
  "planted_markers": {
    "referral_code": "REF-8K2Q",
    "link": "bit.ly/xxxx",
    "contact": "whatsapp"
  },
  "obfuscation": ["leet", "spacing"],
  "reported": true,
  "type": null,
  "queue": "Abuse Filter",
  "priority": null,
  "ground_truth_answer": null
}
```

---

## 3. 향후 진행 로드맵 (`Roadmap`)

해커톤 일정 내에 동작하는 MVP를 빠르게 완성한 뒤, 통계적 검증과 현업 확장성을 단계별로 고도화합니다.

### Phase 1: MVP 구축 — 정책(`.md`) 기반 1차 분류 파이프라인 (최우선)
- [x] 영문 운영 매뉴얼(`spam_policy.md`) 및 금지 조항(Negative Constraints) 확정
- [ ] 실무 근거 기반 5대 유형 합성 데이터셋(`benchmark_tickets.json`) 생성
- [ ] 상용 LLM API와 `spam_policy.md`를 연동하여 분류 결과, 근거 조항(`matched_rule`), 한국어 1줄 요약을 출력하는 End-to-End 파이프라인 구현

### Phase 2: 이중 검증(Gate 2) 및 통계적 재보정(`Recal`) 고도화
- [ ] 보유 정상 티켓 군집(Centroid) 임베딩 및 코사인 유사도 기반 비순응 점수(Nonconformity Score) 산출 모듈(`dual_gate_verifier.py`) 연동
- [ ] **충돌 감지 및 통계적 기권(Abstention):** LLM이 `SPAM`으로 판정했으나 정상 군집 유사도가 임계값($\hat{\lambda}$) 이내인 경계선 티켓을 자동 격리에서 제외하고 `Human Review`로 강제 라우팅
- [ ] **정책 변경 대응 (`EMNLP 2026` 적용):** *Conformalized Large Language Models under Configuration Shift* (Zhu et al., EMNLP 2026)의 `Recal` 원리를 적용하여, `spam_policy.md` 수정 시 소량의 샘플($k=20\sim50$건)만으로 오탐률 통제 임계값을 재보정하는 기능 검증

### Phase 3: 기업 실무 적용을 위한 프로덕션 확장 (Future Work)
- [ ] **로컬 개인정보(PII) 마스킹 게이트:** 외부 LLM API 호출 전 이름·이메일·계좌/카드번호를 자동 치환하는 보안 전처리 레이어 추가
- [ ] **초경량 룰 기반 필터(Gate 0):** 알려진 악성 IP/도메인 및 단순 자동응답 메일을 사전 차단하여 LLM API 비용 절감
- [ ] **CRM/헬프데스크 연동:** Zendesk, Intercom, 채널톡 등과 Webhook으로 연결해 `Human Review` 큐 티켓에 AI 요약 코멘트를 자동 등록

---

## 4. 학술적 근거 (`References`)

* **Zhu et al. (EMNLP 2026):** *Conformalized Large Language Models under Configuration Shift* — 운영 정책(`.md`) 및 프롬프트 변경 시 발생하는 신뢰도 붕괴(Undercoverage)를 진단하고 소량 샘플 기반 재보정(`Recal`)으로 오탐률을 통제하는 근거로 활용
* **Xu et al. (NeurIPS 2026):** *Geometry-Calibrated Conformal Abstention for Language Models* — 임베딩 공간의 기하학적 거리(코사인 유사도)를 활용해 불확실한 예측을 기권(Abstention)하고 사람 검수로 이관하는 이중 검증 설계의 근거로 활용