import json

def create_calibration_file(
    normal_path="../../dataset/normal_tickets.json",
    spam_path="../../dataset/spam_tickets.json",
    output_path="calibration.json",
    sample_size=20
):
    with open(normal_path, "r", encoding="utf-8") as f:
        normals = json.load(f)

    with open(spam_path, "r", encoding="utf-8") as f:
        spams = json.load(f)

    # 모호한 혼합형/인코딩 오류 티켓은 제외하고 명확한 샘플만 추출
    clean_normals = [
        t for t in normals
        if t.get("cluster_type") not in ("encoding_error", "bayesian_poisoning", "phishing")
    ][:sample_size]

    clean_spams = [
        t for t in spams
        if t.get("cluster_type") not in ("encoding_error", "bayesian_poisoning", "phishing")
    ][:sample_size]

    calibration_data = clean_normals + clean_spams

    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(calibration_data, f, ensure_ascii=False, indent=2)

    print(f"✅ '{output_path}' 생성 완료! (정상 {len(clean_normals)}건 + 스팸 {len(clean_spams)}건 = 총 {len(calibration_data)}건)")

if __name__ == "__main__":
    create_calibration_file()