#!/usr/bin/env python3
"""월동 — GenRank.com API v2 스냅샷 수집 스크립트.

- API 키는 환경변수 GENRANK_API_KEY 에서만 읽는다. 저장소나 산출물 어디에도 쓰지 않는다.
- 한국 지수(language=ko)의 '식물 및 가드닝'(animals-plants) 카테고리 순위·질문·답변·주간 기록을
  data/snapshot.json 에 저장한다. (GenRank.com 이용약관 3조: 받은 데이터 보관 허용, 출처 표기)
- 이번 주(향후 7일) 도시별 최저기온 예보는 Open-Meteo(무료, 키 없음)에서 받아 data/weather.json 에 저장한다.
"""
import json
import os
import re
import sys
import time
import urllib.parse
import urllib.request
from datetime import datetime, timezone, timedelta

KST = timezone(timedelta(hours=9))
BASE = "https://www.genrank.com/api/v2"
LANGUAGE = "ko"
CATEGORY = "animals-plants"
TOP_N = 30
HISTORY_WEEKS = 10

CITIES = [
    {"slug": "seoul", "name": "서울", "lat": 37.5665, "lon": 126.9780},
    {"slug": "busan", "name": "부산", "lat": 35.1796, "lon": 129.0756},
    {"slug": "daegu", "name": "대구", "lat": 35.8714, "lon": 128.6014},
    {"slug": "incheon", "name": "인천", "lat": 37.4563, "lon": 126.7052},
    {"slug": "gwangju", "name": "광주", "lat": 35.1595, "lon": 126.8526},
    {"slug": "daejeon", "name": "대전", "lat": 36.3504, "lon": 127.3845},
    {"slug": "suwon", "name": "수원", "lat": 37.2636, "lon": 127.0286},
    {"slug": "chuncheon", "name": "춘천", "lat": 37.8813, "lon": 127.7300},
    {"slug": "gangneung", "name": "강릉", "lat": 37.7519, "lon": 128.8761},
    {"slug": "jeju", "name": "제주", "lat": 33.4996, "lon": 126.5312},
]

WINTER_WORDS = ["겨울", "월동", "추위", "한파", "영하", "찬바람", "저온"]
TEMP_NUMBER = re.compile(r"-?\d+(?:\.\d+)?\s*(?:°|℃|º|도\s*(?:씨|이하|이상|내외|까지|정도|전후)?)")
BALCONY_WORDS = ["베란다", "발코니"]
WATER_WORDS = ["물 주", "물주", "물을 주", "물 주기"]


def get_json(url, headers=None, tries=3):
    last = None
    for attempt in range(tries):
        req = urllib.request.Request(url, headers=headers or {})
        try:
            with urllib.request.urlopen(req, timeout=40) as r:
                return json.loads(r.read().decode("utf-8")), dict(r.headers)
        except Exception as e:  # noqa: BLE001
            last = e
            time.sleep(3 + attempt * 4)
    raise RuntimeError(f"request failed: {url}: {last}")


def genrank(path_q):
    """GenRank API 한 번 호출 (분당 30건 한도 → 호출 사이 2.2초)."""
    url = f"{BASE}/{path_q}"
    if "language=" not in url:
        url += ("&" if "?" in url else "?") + "language=" + LANGUAGE
    key = os.environ.get("GENRANK_API_KEY", "")
    if not key:
        sys.exit("GENRANK_API_KEY 환경변수가 없습니다.")
    data, headers = get_json(url, {"Authorization": "Bearer " + key, "Accept": "application/json"})
    time.sleep(2.2)
    return data, headers


def analyze(results):
    """질문 하나의 AI 답변들에서 '겨울/월동/온도 숫자' 언급을 센다."""
    out = []
    for r in results.get("responses", []):
        text = r.get("response_text") or ""
        winter = any(w in text for w in WINTER_WORDS)
        temp = bool(TEMP_NUMBER.search(text))
        out.append({
            "model_id": r.get("model_id"),
            "status": r.get("status"),
            "measured_at": r.get("measured_at"),
            "response_text": text,
            "mentions_winter": winter,
            "mentions_temp_number": temp,
            "mentions_balcony": any(w in text for w in BALCONY_WORDS),
            "mentions_watering": any(w in text for w in WATER_WORDS),
        })
    return out


def main():
    snapshot = {"fetched_at": datetime.now(KST).isoformat(timespec="seconds")}

    # 1) 최신 완료 주 확인
    runs, hdr = genrank("/runs?language=ko&limit=20")
    latest = None
    for run in runs.get("runs", []):
        if run.get("scope") == "national" and run.get("language") == LANGUAGE and run.get("status") == "completed":
            if latest is None or run.get("week_start", "") > latest.get("week_start", ""):
                latest = run
    snapshot["latest_run"] = latest
    snapshot["week_start"] = latest["week_start"] if latest else None

    # 2) 카테고리 · 순위 · 질문 · 주간 기록
    cat, _ = genrank(f"/categories/{CATEGORY}")
    snapshot["category"] = cat.get("category")
    snapshot["category_children"] = cat.get("children", [])

    rankings, _ = genrank(f"/categories/{CATEGORY}/rankings?limit=100")
    snapshot["week_start"] = rankings.get("week_start") or snapshot["week_start"]
    snapshot["previous_week"] = rankings.get("previous_week")
    snapshot["methodology_version"] = rankings.get("methodology_version")
    snapshot["rankings"] = rankings.get("rankings", [])[:TOP_N]
    snapshot["rankings_total"] = rankings.get("total")

    questions, _ = genrank(f"/categories/{CATEGORY}/questions?limit=50")
    snapshot["questions_meta"] = questions.get("questions", [])

    history, _ = genrank(f"/categories/{CATEGORY}/history?weeks={HISTORY_WEEKS}&top={TOP_N}")
    snapshot["history"] = {
        "weeks": [w.get("week_start") for w in history.get("weeks", [])],
        "entities": history.get("entities", []),
        "points": history.get("points", []),
    }

    # 3) 측정된 활성 질문들의 AI 답변 (질문 하나 = 1건)
    active = [q for q in snapshot["questions_meta"]
              if q.get("status") == "active" and (q.get("weeks_measured") or 0) > 0]
    q_results = []
    for q in active[:5]:
        res, _ = genrank(f"/questions/{urllib.parse.quote(q['slug'])}/results")
        res["_analysis"] = analyze(res)
        q_results.append(res)
    snapshot["question_results"] = q_results

    # 4) 발견 숫자: 답변 수 / 겨울 언급 / 온도 숫자 언급
    all_resp = [a for q in q_results for a in q["_analysis"]]
    snapshot["discovery"] = {
        "questions": len(q_results),
        "responses": len(all_resp),
        "ok_responses": len([a for a in all_resp if a["status"] == "ok"]),
        "winter_mentions": len([a for a in all_resp if a["mentions_winter"]]),
        "temp_number_mentions": len([a for a in all_resp if a["mentions_temp_number"]]),
        "balcony_mentions": len([a for a in all_resp if a["mentions_balcony"]]),
        "watering_mentions": len([a for a in all_resp if a["mentions_watering"]]),
    }

    os.makedirs("data", exist_ok=True)
    with open("data/snapshot.json", "w", encoding="utf-8") as f:
        json.dump(snapshot, f, ensure_ascii=False, indent=1)

    # 5) 이번 주 최저기온 예보 (Open-Meteo, 무료·키 없음)
    lat = ",".join(str(c["lat"]) for c in CITIES)
    lon = ",".join(str(c["lon"]) for c in CITIES)
    w_url = ("https://api.open-meteo.com/v1/forecast?latitude=" + lat + "&longitude=" + lon +
             "&daily=temperature_2m_min,temperature_2m_max,weather_code&timezone=Asia%2FSeoul&forecast_days=7")
    wdata, _ = get_json(w_url)
    weather = {"fetched_at": datetime.now(KST).isoformat(timespec="seconds"), "cities": []}
    for city, loc in zip(CITIES, wdata):
        daily = loc["daily"]
        mins = daily["temperature_2m_min"]
        k = min(range(len(mins)), key=lambda i: mins[i])
        weather["cities"].append({
            **city,
            "days": daily["time"],
            "min": mins,
            "max": daily["temperature_2m_max"],
            "week_min": mins[k],
            "week_min_day": daily["time"][k],
            "week_max": max(daily["temperature_2m_max"]),
        })
    with open("data/weather.json", "w", encoding="utf-8") as f:
        json.dump(weather, f, ensure_ascii=False, indent=1)

    print("week_start:", snapshot["week_start"], "| rankings:", len(snapshot["rankings"]),
          "| questions:", len(q_results), "| responses:", snapshot["discovery"]["responses"],
          "| winter:", snapshot["discovery"]["winter_mentions"],
          "| temp numbers:", snapshot["discovery"]["temp_number_mentions"])
    print("seoul week min:", weather["cities"][0]["week_min"], "on", weather["cities"][0]["week_min_day"])
    print("quota headers:", {k: v for k, v in hdr.items() if "quota" in k.lower() or "ratelimit" in k.lower()})


if __name__ == "__main__":
    main()
