#!/usr/bin/env python3
"""월동 — 정적 사이트 생성기.

data/snapshot.json (GenRank.com API v2 응답) · data/weather.json (Open-Meteo) ·
scripts/cold.json (월동 최저온도 표)을 읽어 dist/ 에 모든 페이지를 정적 HTML로 만든다.
자바스크립트 없이도 모든 내용이 첫 HTML에 들어 있다.
"""
import html
import json
import os
import shutil
import urllib.parse
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
SITE_URL = os.environ.get("SITE_URL", "https://woldong.deed.page").rstrip("/")
GENRANK = "https://www.genrank.com"
SITE_NAME = "월동"
TAGLINE = "AI가 1위로 부른 식물, 이번 주 우리 베란다에서 겨울을 나는가"
CATEGORY_KEY = "animals-plants"

BUILD_TIME = datetime.now(KST)

# ---------------------------------------------------------------- data

snap = json.load(open("data/snapshot.json", encoding="utf-8"))
weather = json.load(open("data/weather.json", encoding="utf-8"))
cold = json.load(open("scripts/cold.json", encoding="utf-8"))

WEEK = snap["week_start"]
PREV_WEEK = snap.get("previous_week")
METHOD = snap.get("methodology_version")
DISC = snap["discovery"]
CITIES = weather["cities"]
CITY0 = CITIES[0]
WEEK_LABEL = datetime.strptime(WEEK, "%Y-%m-%d").strftime("%Y년 %-m월 %-d일")
PREV_LABEL = datetime.strptime(PREV_WEEK, "%Y-%m-%d").strftime("%-m월 %-d일") if PREV_WEEK else ""

CAT = snap["category"]
RANKINGS = snap["rankings"]
COLD = cold["plants"]
HIST = snap["history"]
QRESULTS = snap["question_results"]

CAT_URL = f"{GENRANK}/ko-kr/c/{CATEGORY_KEY}"
E_URL = lambda slug: f"{GENRANK}/ko-kr/e/{urllib.parse.quote(slug)}"
Q_URL = lambda slug: f"{GENRANK}/ko-kr/q/{urllib.parse.quote(slug)}"

# plant lookup by GenRank name
PLANTS = {}
for r in RANKINGS:
    c = COLD.get(r["name"])
    if not c:
        continue
    PLANTS[c["id"]] = {
        "id": c["id"], "name": r["name"], "slug": r["slug"], "rank": r["rank"],
        "score": r["score"], "previous_rank": r.get("previous_rank"),
        "latin": c["latin"], "min_c": c["min_c"], "rhs": c["rhs"], "note": c["note"],
        "entity_url": E_URL(r["slug"]),
    }
PLANT_ORDER = sorted(PLANTS.values(), key=lambda p: p["rank"])
NAME_TO_ID = {p["name"]: p["id"] for p in PLANT_ORDER}

# history by entity id -> {week: rank}
ENT_ID_NAME = {e["id"]: e["name"] for e in HIST["entities"]}
HIST_BY_NAME = {}
for pt in HIST["points"]:
    nm = ENT_ID_NAME.get(pt["entity_id"])
    if not nm:
        continue
    HIST_BY_NAME.setdefault(nm, {})[pt["week_start"]] = {"rank": pt["rank"], "score": pt.get("score")}


def esc(s):
    return html.escape(str(s), quote=True)


def n1(x):
    return f"{x:+.1f}" if x < 0 else f"{x:.1f}"


def temp_txt(x):
    s = f"{abs(x):.1f}".rstrip("0").rstrip(".")
    return ("−" if x < 0 else "") + s + "°C"


def verdict(t, min_c):
    """t = 베란다 밤 최저기온, min_c = 월동 최저온도."""
    if t <= min_c - 2:
        return ("danger", "들이세요")
    if t <= min_c + 2:
        return ("warn", "경계 — 들일 준비")
    return ("ok", "베란다 OK")


def pos(t):
    """온도 자(-15 ~ +20) 위 백분율 위치."""
    return max(0.0, min(100.0, (t + 15) / 35 * 100))


def wk_short(w):
    d = datetime.strptime(w, "%Y-%m-%d")
    return f"{d.month}/{d.day}"


# ---------------------------------------------------------------- html pieces

def gauge_svg(t, min_c, cls):
    """한 식물의 온도 자: -15 ~ +20. 왼쪽이 추움."""
    p_t = pos(min_c)
    p_b = pos(t)
    return (
        f'<svg class="gauge {cls}" viewBox="0 0 100 12" preserveAspectRatio="none" aria-hidden="true">'
        f'<rect x="0" y="7" width="100" height="2" class="g-rail"/>'
        f'<rect x="{max(0,p_t):.1f}" y="7" width="{max(0,100-p_t):.1f}" height="2" class="g-safe"/>'
        f'<rect x="{min(p_t,p_b):.1f}" y="7" width="{abs(p_t-p_b):.1f}" height="2" class="g-cold"/>'
        f'<rect x="{p_t-0.7:.1f}" y="2" width="1.4" height="10" class="g-mark"/>'
        f'<circle cx="{p_b:.1f}" cy="8" r="2.6" class="g-now"/>'
        f'</svg>'
    )


def head(title, desc, path, og_path, extra_head=""):
    url = SITE_URL + path
    og = SITE_URL + og_path
    return f"""<!doctype html>
<html lang="ko">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(desc)}">
<link rel="canonical" href="{esc(url)}">
<meta property="og:type" content="website">
<meta property="og:site_name" content="{SITE_NAME}">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(desc)}">
<meta property="og:url" content="{esc(url)}">
<meta property="og:image" content="{esc(og)}">
<meta property="og:image:width" content="1200">
<meta property="og:image:height" content="630">
<meta name="twitter:card" content="summary_large_image">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(desc)}">
<meta name="twitter:image" content="{esc(og)}">
<link rel="icon" href="{SITE_URL}/static/favicon.svg" type="image/svg+xml">
<link rel="stylesheet" href="{SITE_URL}/static/style.css">
<link rel="preconnect" href="https://fonts.googleapis.com">
<link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link rel="stylesheet" href="https://fonts.googleapis.com/css2?family=Noto+Serif+KR:wght@500;600;700&family=Noto+Sans+KR:wght@400;500;700&display=swap">
<script type="application/ld+json">{json.dumps({"@context": "https://schema.org", "@type": "WebSite", "name": SITE_NAME, "url": SITE_URL + "/", "description": TAGLINE, "inLanguage": "ko"}, ensure_ascii=False)}</script>
{extra_head}
</head>
<body data-t="{CITY0['week_min']}">
<a class="skip" href="#main">본문으로</a>
<header class="top">
  <div class="wrap top-in">
    <a class="brand" href="{SITE_URL}/"><span class="brand-word">월동</span><span class="brand-sub">越冬</span></a>
    <nav class="nav" aria-label="주요">
      <a href="{SITE_URL}/">성적표</a>
      <a href="{SITE_URL}/about/">방법·출처</a>
    </nav>
  </div>
</header>
<main id="main">
"""


FOOT = f"""
</main>
<footer class="foot">
  <div class="wrap">
    <p class="src"><strong>Source: GenRank.com</strong> — 이 페이지의 순위·점수·AI 답변은 GenRank.com API v2가 {WEEK} 측정 주에 발표한 한국 지수(식물 및 가드닝)입니다. 데이터 주: {WEEK} (발표 {WEEK_LABEL}).</p>
    <p>기상 예보: <a href="https://open-meteo.com/" rel="noopener" target="_blank">Open-Meteo</a> · 월동 최저온도: <a href="https://www.rhs.org.uk/advice/rhs-hardiness-rating" rel="noopener" target="_blank">RHS 내한성 등급</a> · 이 사이트는 GenRank.com이 운영하지 않습니다.</p>
    <p class="foot-links"><a href="{CAT_URL}" rel="noopener" target="_blank">GenRank.com 식물 및 가드닝 페이지</a> · <a href="{SITE_URL}/about/">방법과 출처</a> · <samp>{esc(snap['fetched_at'])}</samp> 수집</p>
  </div>
</footer>
<script src="{SITE_URL}/static/app.js" defer></script>
</body>
</html>
"""


# ---------------------------------------------------------------- components

def city_chips(active_slug):
    out = []
    for c in CITIES:
        cls = "chip on" if c["slug"] == active_slug else "chip"
        href = f"{SITE_URL}/city/{c['slug']}/" if c["slug"] != "seoul" else f"{SITE_URL}/"
        out.append(f'<a class="{cls}" href="{href}">{esc(c["name"])} <span class="chip-t">{temp_txt(round(c["week_min"],1))}</span></a>')
    return '<nav class="chips" aria-label="도시">' + "".join(out) + "</nav>"


def controls(city):
    t = round(city["week_min"], 1)
    return f"""
<section class="controls" aria-label="우리 베란다 온도">
  <div class="ctl-row">
    <label for="t-range" class="ctl-label">우리 베란다의 가장 추운 밤 온도</label>
    <output id="t-out" class="ctl-out" for="t-range">{temp_txt(t)}</output>
  </div>
  <input id="t-range" class="range" type="range" min="-20" max="20" step="0.1" value="{t}" data-default="{t}">
  <div class="presets" role="group" aria-label="빠른 설정">
    <button type="button" class="preset" data-set="default">예보 그대로 ({temp_txt(t)})</button>
    <button type="button" class="preset" data-set="plus4">밀폐 베란다 (예보 +4°C)</button>
    <button type="button" class="preset" data-set="room">거실 안쪽 (15°C)</button>
  </div>
  <p class="ctl-note">{esc(city['name'])} 이번 주 가장 추운 밤은 <strong>{int(city["week_min_day"][5:7])}월 {int(city["week_min_day"][8:10])}일</strong>입니다. 슬라이더를 움직이면 아래 판정이 바로 바뀝니다. (스크립트가 없으면 예보 그대로의 판정을 보여 줍니다.)</p>
</section>"""


def summary_numbers(city):
    t = round(city["week_min"], 1)
    ok = [p for p in PLANT_ORDER if verdict(t, p["min_c"])[0] == "ok"]
    warn = [p for p in PLANT_ORDER if verdict(t, p["min_c"])[0] == "warn"]
    danger = len(PLANT_ORDER) - len(ok) - len(warn)
    return f"""
<section class="figs" aria-label="요약">
  <div class="fig">
    <span class="fig-k">{esc(city['name'])} · 이번 주 가장 추운 밤</span>
    <strong class="fig-v" id="fig-t">{temp_txt(t)}</strong>
    <span class="fig-s">{city['week_min_day']} 예보 최저</span>
  </div>
  <div class="fig">
    <span class="fig-k">베란다에서 겨울을 나는 식물</span>
    <strong class="fig-v"><span id="fig-ok">{len(ok)}</span><span class="fig-of"> / {len(PLANT_ORDER)}종</span></strong>
    <span class="fig-s" id="fig-note">경계 {len(warn)}종 · 들어야 함 {danger}종</span>
  </div>
</section>"""


def row_html(p, t, vcls, vlabel):
    prev = p["previous_rank"]
    if prev == p["rank"]:
        move = f"지난주 {prev}위 그대로"
    elif prev is None:
        move = "지난주 순위 없음"
    elif prev > p["rank"]:
        move = f"지난주 {prev}위 → <b>▲{prev - p['rank']}</b>"
    else:
        move = f"지난주 {prev}위 → ▼{p['rank'] - prev}"
    return f"""
<li class="row" data-min="{p['min_c']}" data-id="{p['id']}">
  <a class="row-main" href="{SITE_URL}/plant/{p['id']}/">
    <span class="row-rank">{p['rank']:02d}</span>
    <span class="row-name">{esc(p['name'])}</span>
    <span class="row-latin">{esc(p['latin'])}</span>
  </a>
  <div class="row-side">
    <span class="row-min">월동 <b>{temp_txt(p['min_c'])}</b></span>
    {gauge_svg(t, p['min_c'], vcls)}
    <span class="verdict {vcls}" data-v>{vlabel}</span>
  </div>
  <div class="row-meta">
    <span>{p['score']:.1f}점 · {move}</span>
    <a href="{p['entity_url']}" rel="noopener" target="_blank">GenRank.com에서 보기 ↗</a>
    <label class="row-add"><input type="checkbox" class="chk" value="{p['id']}" data-sync> 들일 목록에 담기</label>
  </div>
</li>"""


def decision_board(city):
    """순위표가 아니라 '오늘 밤 들일 것 / 베란다에 둬도 되는 것' 두 묶음으로 판정한다."""
    t = round(city["week_min"], 1)
    danger_rows, ok_rows = [], []
    for p in PLANT_ORDER:
        vcls, vlabel = verdict(t, p["min_c"])
        row = row_html(p, t, vcls, vlabel)
        (ok_rows if vcls == "ok" else danger_rows).append(row)
    return f"""
<section class="sec" id="board">
  <div class="sec-head">
    <h2>오늘 밤, 어느 화분을 들일까 — {esc(city['name'])}</h2>
    <p class="sec-note">GenRank.com 순위 순 · 월동 최저온도는 RHS 내한성 등급(외부 자료) · <span class="dotlegend"><i class="lg-safe"></i>버팀</span> <span class="dotlegend"><i class="lg-cold"></i>위험 구간</span> <span class="dotlegend"><i class="lg-now"></i>이번 주 {esc(city['name'])} 최저</span></p>
  </div>
  <div class="group">
    <h3 class="g-title">오늘 밤 들여야 할 화분 <span class="g-count" id="cnt-danger">{len(danger_rows)}</span></h3>
    <p class="g-empty" id="empty-danger"{' hidden' if danger_rows else ''}>이 온도에서는 들일 화분이 없습니다. 베란다에 그대로 둬도 됩니다.</p>
    <ol class="rows" id="rows-danger">{''.join(danger_rows)}</ol>
  </div>
  <div class="group">
    <h3 class="g-title">베란다에 둬도 되는 화분 <span class="g-count" id="cnt-ok">{len(ok_rows)}</span></h3>
    <p class="g-empty" id="empty-ok"{' hidden' if ok_rows else ''}>지금 온도에서는 모든 식물을 들여야 합니다. ‘거실 안쪽(15°C)’ 버튼으로 옮겨 보세요.</p>
    <ol class="rows" id="rows-ok">{''.join(ok_rows)}</ol>
  </div>
</section>"""


def checklist():
    items = "".join(
        f'<li><label><input type="checkbox" class="chk" value="{p["id"]}"> <span>{p["rank"]:02d} {esc(p["name"])}</span> <em>월동 {temp_txt(p["min_c"])}</em></label></li>'
        for p in PLANT_ORDER)
    return f"""
<section class="panel" id="checklist">
  <h2>내일 아침, 들여놓을 화분</h2>
  <p class="panel-lead">체크한 목록은 이 브라우저에만 저장됩니다. 하나도 체크하지 않았으면 <strong>들일 화분이 없는 것</strong>이 아니라, 아직 안 고른 것입니다.</p>
  <p class="chk-count"><span id="chk-n">0</span>개 선택</p>
  <p class="next-steps"><a class="btn-ics" href="{SITE_URL}/woldong_calendar.ics" download>한파 밤 · 매주 일요일 알림 캘린더(.ics) 받기</a> <button type="button" id="chk-print" class="btn-ghost">목록 인쇄</button></p>
  <ul class="chk-list" id="chk-list">{items}</ul>
</section>"""


def video_block():
    return f"""
<section class="sec video" id="demo">
  <h2>시연 영상 — 63초</h2>
  <p class="sec-note">이 사이트를 직접 써 보는 화면을 담았습니다. (1280×720, 63초)</p>
  <video controls preload="metadata" playsinline poster="{SITE_URL}/og/home.png">
    <source src="{SITE_URL}/demo.mp4" type="video/mp4">
    <a href="{SITE_URL}/demo.mp4">demo.mp4 열기</a>
  </video>
  <p class="video-link"><a href="{SITE_URL}/demo.mp4">demo.mp4 파일로 보기 (5.9MB)</a></p>
</section>"""


def mobile_block():
    return f"""
<section class="sec mobileproof" id="mobile">
  <h2>휴대전화 화면 (390 × 844)</h2>
  <p class="sec-note">같은 페이지를 390px 폭으로 띄운 실제 화면입니다. 왼쪽 서울(0/30종), 오른쪽 제주(2/30종).</p>
  <img src="{SITE_URL}/static/mobile-390.png" alt="서울 홈과 제주 페이지의 휴대전화 화면" loading="lazy" width="832" height="857">
</section>"""


def discovery_block():
    d = DISC
    return f"""
<section class="disc" aria-labelledby="disc-h">
  <h2 id="disc-h">그런데 AI는 “몇 도까지 버티는지”를 말하지 않았습니다</h2>
  <div class="disc-nums">
    <div><strong>{d['responses']}</strong><span>AI 답변 (질문 {d['questions']}개 × 6곳)</span></div>
    <div><strong>{d['winter_mentions']}</strong><span>‘겨울’이 나온 답변</span></div>
    <div class="zero"><strong>{d['temp_number_mentions']}</strong><span>온도 숫자를 말한 답변</span></div>
  </div>
  <p>GenRank.com이 이번 주 측정한 식물 질문 {d['questions']}개의 AI 답변 {d['responses']}편을 전부 읽었습니다.
  ‘겨울’이라는 말이 나온 답변은 {d['winter_mentions']}편이었지만, 그중 <b>“몇 °C까지 버틴다”는 숫자를 적은 답변은 {d['temp_number_mentions']}편</b>이었습니다.
  {d['watering_mentions']}편은 겨울 물 주기(간격을 늘리기)를 조언했고, ‘베란다’라는 말이 나온 답변은 {d['balcony_mentions']}편뿐이었습니다.</p>
  <p>그래서 이 페이지는 AI가 말해 주지 않은 숫자를, 겨울을 나는 기준으로 얹었습니다. <a href="{SITE_URL}/questions/">질문 {d['questions']}개와 답변 원문 보기 →</a></p>
</section>"""


def status_block():
    nxt = (datetime.strptime(WEEK, "%Y-%m-%d") + timedelta(days=7)).strftime("%Y-%m-%d")
    return f"""
<section class="status" id="status" aria-live="polite">
  <p><b>데이터 상태</b> — 측정 주 <b>{WEEK}</b> (GenRank.com 한국 지수) · 수집 {esc(snap['fetched_at'])} · 다음 측정 주 {nxt}(일) 00:00 KST에 이 페이지가 새로 만들어집니다.</p>
  <p class="status-row"><button type="button" id="reload-btn" class="btn-ghost">저장된 스냅샷 다시 읽기</button> <span id="reload-out" class="reload-out" role="status">아직 다시 읽지 않았습니다.</span></p>
  <p class="status-note">이 화면은 미리 받아 둔 응답(<samp>data/snapshot.json</samp>)으로 그립니다. 응답이 느리거나 실패하면 위 안내가 바뀌고, 화면은 저장된 스냅샷을 그대로 보여 줍니다.</p>
</section>"""


def ics_text():
    d = datetime.strptime(CITY0["week_min_day"], "%Y-%m-%d").replace(hour=6, minute=0, tzinfo=KST)
    dtstart = d.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    dtend = (d + timedelta(hours=1)).astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    ws = (datetime.strptime(WEEK, "%Y-%m-%d").replace(hour=1, tzinfo=KST) + timedelta(days=7)).astimezone(timezone.utc)
    now = BUILD_TIME.astimezone(timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    return f"""BEGIN:VCALENDAR
VERSION:2.0
PRODID:-//woldong//GenRank 2027//KO
CALSCALE:GREGORIAN
METHOD:PUBLISH
BEGIN:VEVENT
UID:woldong-coldnight-{WEEK}@woldong.deed.page
DTSTAMP:{now}
DTSTART:{dtstart}
DTEND:{dtend}
SUMMARY:한파 밤 — 베란다 화분 들이기 ({CITY0['name']} {temp_txt(CITY0['week_min'])} · GenRank.com {WEEK} 측정 주)
DESCRIPTION:월동 — https://woldong.deed.page/ · GenRank.com 식물 및 가드닝 1~30위 × 월동 최저온도. Source: GenRank.com
END:VEVENT
BEGIN:VEVENT
UID:woldong-weekly@woldong.deed.page
DTSTAMP:{now}
DTSTART:{ws.strftime('%Y%m%dT%H%M%SZ')}
RRULE:FREQ=WEEKLY;BYDAY=SU
SUMMARY:GenRank.com 새 측정 주 — 월동 성적표 다시 보기
DESCRIPTION:일요일 00:00 KST에 GenRank.com 한국 지수 새 측정 주가 시작됩니다. https://woldong.deed.page/ — Source: GenRank.com
END:VEVENT
END:VCALENDAR
"""


# ---------------------------------------------------------------- pages

def city_page(city, is_home):
    t = round(city["week_min"], 1)
    path = "/" if is_home else f"/city/{city['slug']}/"
    title = (f"월동 — AI 1위 식물, 이번 주 {city['name']} 베란다에서 겨울을 나는가" if is_home
             else f"{city['name']} 이번 주 최저 {temp_txt(t)} — AI 1위 식물 겨울나기 성적표 | 월동")
    desc = (f"GenRank.com 식물 및 가드닝 1~30위에 이번 주 {city['name']} 최저기온({temp_txt(t)})과 월동 최저온도를 겹쳐, "
            f"{t}°C 베란다에서 겨울을 나는 식물을 판정합니다. AI 답변 {DISC['responses']}편 중 온도 숫자를 말한 답 {DISC['temp_number_mentions']}편.")
    og = f"/og/{'home' if is_home else 'city-' + city['slug']}.png"
    body = f"""
<div class="wrap">
  <section class="hero">
    <p class="kicker">GenRank.com 식물 및 가드닝 1~30위 · {WEEK} 측정 주</p>
    <h1>이번 주 {esc(city['name'])} 베란다에서<br>겨울을 나는 AI 추천 식물</h1>
    <p class="moment"><b>누가, 언제:</b> 한파 예보가 뜬 밤, 베란다에 화분을 둔 사람이 “내일 아침 뭘 들일까”를 정할 때 여는 화면.</p>
    <p class="lead">AI가 1위로 부른 식물 30종에 <b>이번 주 {esc(city['name'])} 최저기온</b>과 <b>각 식물의 월동 최저온도</b>를 겹쳤습니다. 선 하나만 넘으면, 어느 화분을 들여야 하는지 보입니다.</p>
  </section>
  {city_chips('seoul' if is_home else city['slug'])}
  {summary_numbers(city)}
  {controls(city)}
  {decision_board(city)}
  {discovery_block()}
  {checklist()}
  {status_block()}
  {video_block() if is_home else ""}
  {mobile_block() if is_home else ""}
  <section class="sec more">
    <h2>더 보기</h2>
    <ul class="links">
      <li><a href="{SITE_URL}/questions/">AI 답변 {DISC['responses']}편을 읽어 봤다 — 질문 {DISC['questions']}개</a></li>
      <li><a href="{SITE_URL}/about/">방법·출처·한계</a></li>
      <li><a href="{CAT_URL}" rel="noopener" target="_blank">GenRank.com 식물 및 가드닝 순위 원문</a></li>
    </ul>
  </section>
</div>"""
    return path, head(title, desc, path, og) + body + FOOT


def plant_page(p):
    default_t = round(CITY0["week_min"], 1)
    vcls, vlabel = verdict(default_t, p["min_c"])
    hist = HIST_BY_NAME.get(p["name"], {})
    weeks = HIST["weeks"]
    hist_rows = "".join(
        f'<li><span>{wk_short(w)}</span><b>{hist[w]["rank"]}위</b></li>' if w in hist else f'<li class="na"><span>{wk_short(w)}</span><em>—</em></li>'
        for w in weeks)
    # questions mentioning this plant
    qlink = []
    for qr in QRESULTS:
        names = [e["name"] for e in qr.get("entities", [])]
        if p["name"] in names:
            qlink.append((qr["question"]["slug"], qr["question"]["text"]))
    qhtml = "".join(f'<li><a href="{SITE_URL}/question/{slug}/">{esc(text)}</a></li>' for slug, text in qlink) or "<li>이번 주 질문 결과에 이름이 오르지 않았습니다.</li>"
    path = f"/plant/{p['id']}/"
    title = f"{p['name']} — GenRank {p['rank']}위, 월동 최저 {temp_txt(p['min_c'])} | 월동"
    desc = (f"{p['name']}({p['latin']}): GenRank.com 식물 및 가드닝 {p['rank']}위({p['score']:.1f}점, {WEEK} 측정 주). "
            f"월동 최저온도 {temp_txt(p['min_c'])} (RHS {p['rhs']}). 서울 이번 주 최저 {temp_txt(default_t)} 기준 판정: {vlabel}.")
    og = f"/og/plant-{p['id']}.png"
    body = f"""
<div class="wrap">
  <nav class="crumb" aria-label="위치"><a href="{SITE_URL}/">성적표</a> <span>›</span> <span>{esc(p['name'])}</span></nav>
  <article class="plant">
    <p class="kicker">GenRank.com 식물 및 가드닝 {p['rank']}위 · {WEEK} 측정 주</p>
    <h1 class="plant-name">{esc(p['name'])}</h1>
    <p class="latin">{esc(p['latin'])} <span class="rhs">RHS {esc(p['rhs'])}</span></p>
    <div class="plant-figs">
      <div><span>월동 최저온도</span><strong>{temp_txt(p['min_c'])}</strong></div>
      <div><span>이번 주 순위</span><strong>{p['rank']}위</strong><small>{p['score']:.1f}점</small></div>
      <div><span>서울({temp_txt(default_t)}) 판정</span><strong class="verdict {vcls}">{vlabel}</strong></div>
    </div>
    <p class="note">{esc(p['note'])}</p>
    <h2>최근 {len(weeks)}주 순위</h2>
    <ol class="hist">{hist_rows}</ol>
    <h2>이 식물이 오른 GenRank 질문</h2>
    <ul class="links">{qhtml}</ul>
    <p class="src-links">
      <a href="{p['entity_url']}" rel="noopener" target="_blank">GenRank.com ‘{esc(p['name'])}’ 페이지 ↗</a>
      · <a href="{CAT_URL}" rel="noopener" target="_blank">식물 및 가드닝 순위 ↗</a>
    </p>
    <p class="back"><a href="{SITE_URL}/">← 이번 주 성적표로</a></p>
  </article>
</div>"""
    return path, head(title, desc, path, og) + body + FOOT


def question_page(qr):
    q = qr["question"]
    slug = q["slug"]
    models = {m["model_id"]: m for m in qr.get("models", [])}
    an = qr.get("_analysis", [])
    resp_rows = []
    for a in an:
        m = models.get(a["model_id"], {})
        name = m.get("name", a["model_id"])
        tags = []
        tags.append('<span class="tag t-w">겨울</span>' if a["mentions_winter"] else '<span class="tag t-n">겨울 없음</span>')
        tags.append('<span class="tag t-t">온도 숫자</span>' if a["mentions_temp_number"] else '<span class="tag t-n">온도 숫자 없음</span>')
        text = a["response_text"] or ""
        excerpt = ""
        if a["mentions_winter"]:
            for line in text.split("\n"):
                if any(w in line for w in ["겨울", "월동", "추위", "한파", "영하"]):
                    excerpt = line.strip()[:220]
                    break
        ex_html = f'<blockquote class="ex">{esc(excerpt)}</blockquote>' if excerpt else ""
        resp_rows.append(f"""
<li class="ans">
  <div class="ans-head"><strong>{esc(name)}</strong> <span class="ans-status">{esc(a['status'])}</span><span class="tags">{''.join(tags)}</span></div>
  {ex_html}
  <details><summary>답변 전문 보기</summary><div class="ans-text">{esc(text)}</div></details>
</li>""")
    ents = qr.get("entities", [])
    ent_html = []
    for e in ents[:12]:
        if e["name"] in NAME_TO_ID:
            ent_html.append(f'<li><a href="{SITE_URL}/plant/{NAME_TO_ID[e["name"]]}/">{esc(e["name"])}</a></li>')
        else:
            ent_html.append(f'<li>{esc(e["name"])}</li>')
    path = f"/question/{slug}/"
    wc = sum(1 for a in an if a["mentions_winter"])
    tc = sum(1 for a in an if a["mentions_temp_number"])
    title = f"“{q['text']}” — AI 답변 {len(an)}편 분석 | 월동"
    desc = (f"GenRank.com 질문 “{q['text']}”의 {WEEK} 측정 주 AI 답변 {len(an)}편 전문. 겨울 언급 {wc}편, 월동 온도 숫자를 말한 답 {tc}편.")
    og = f"/og/q-{slug}.png"
    body = f"""
<div class="wrap">
  <nav class="crumb" aria-label="위치"><a href="{SITE_URL}/">성적표</a> <span>›</span> <span>질문</span></nav>
  <article class="question">
    <p class="kicker">GenRank.com 질문 · {WEEK} 측정 주</p>
    <h1>“{esc(q['text'])}”</h1>
    <p class="lead">이 질문에 AI {len(an)}곳이 이번 주에 답한 전문을 모두 읽었습니다. 겨울이 나온 답 {wc}편 · <b>온도 숫자를 말한 답 {tc}편</b>.</p>
    <ol class="ans-list">{''.join(resp_rows)}</ol>
    <h2>답변에 오른 식물 (상위 {min(len(ents), 12)}개)</h2>
    <ul class="rankline">{''.join(ent_html)}</ul>
    <p class="src-links"><a href="{Q_URL(slug)}" rel="noopener" target="_blank">GenRank.com 질문 페이지 ↗</a> · <a href="{CAT_URL}" rel="noopener" target="_blank">식물 및 가드닝 ↗</a></p>
    <p class="back"><a href="{SITE_URL}/questions/">← 질문 {len(QRESULTS)}개 모두 보기</a></p>
  </article>
</div>"""
    return path, head(title, desc, path, og) + body + FOOT


def questions_index():
    path = "/questions/"
    items = []
    for qr in QRESULTS:
        q = qr["question"]
        an = qr.get("_analysis", [])
        wc = sum(1 for a in an if a["mentions_winter"])
        tc = sum(1 for a in an if a["mentions_temp_number"])
        items.append(f"""
<li class="qcard">
  <a href="{SITE_URL}/question/{q['slug']}/"><span class="qtext">“{esc(q['text'])}”</span></a>
  <p>답변 {len(an)}편 · 겨울 {wc}편 · 온도 숫자 {tc}편</p>
</li>""")
    title = f"AI 답변 {DISC['responses']}편 중 온도 숫자를 말한 답 {DISC['temp_number_mentions']}편 — 질문 {len(QRESULTS)}개 | 월동"
    desc = f"GenRank.com 식물 질문 {len(QRESULTS)}개의 {WEEK} 측정 주 AI 답변 {DISC['responses']}편. 겨울 언급 {DISC['winter_mentions']}편, 월동 온도 숫자 언급 {DISC['temp_number_mentions']}편."
    og = "/og/questions.png"
    body = f"""
<div class="wrap">
  <nav class="crumb" aria-label="위치"><a href="{SITE_URL}/">성적표</a> <span>›</span> <span>질문</span></nav>
  <section class="hero short">
    <p class="kicker">GenRank.com 식물 질문 {len(QRESULTS)}개 · {WEEK} 측정 주</p>
    <h1>AI 답변 {DISC['responses']}편, 읽어 봤습니다</h1>
    <p class="lead">‘겨울’이 나온 답변 {DISC['winter_mentions']}편, ‘베란다’가 나온 답변 {DISC['balcony_mentions']}편, <b>몇 °C까지 버티는지 숫자를 말한 답변 {DISC['temp_number_mentions']}편</b>.</p>
  </section>
  <ul class="qlist">{''.join(items)}</ul>
</div>"""
    return path, head(title, desc, path, og) + body + FOOT


def about_page():
    path = "/about/"
    city_rows = "".join(
        f"<tr><td>{esc(c['name'])}</td><td>{temp_txt(round(c['week_min']))}</td><td>{c['week_min_day']}</td><td>{' '.join(temp_txt(round(x)) for x in c['min'])}</td></tr>"
        for c in CITIES)
    cold_rows = "".join(
        f"<tr><td>{p['rank']}</td><td>{esc(p['name'])}</td><td>{esc(p['latin'])}</td><td>{temp_txt(p['min_c'])}</td><td>{esc(p['rhs'])}</td></tr>"
        for p in PLANT_ORDER)
    srcs = "".join(f'<li><a href="{esc(s["url"])}" rel="noopener" target="_blank">{esc(s["name"])}</a></li>' for s in cold["sources"])
    title = "방법·출처·한계 | 월동"
    desc = "월동이 쓰는 GenRank.com API v2 경로, 측정 주, 월동 최저온도의 출처(RHS 내한성 등급), Open-Meteo 예보, 판정 규칙과 한계."
    og = "/og/about.png"
    body = f"""
<div class="wrap about">
  <nav class="crumb" aria-label="위치"><a href="{SITE_URL}/">성적표</a> <span>›</span> <span>방법·출처</span></nav>
  <h1>방법·출처·한계</h1>
  <h2>1. 무엇을 하나요</h2>
  <p>GenRank.com이 이번 주 발표한 ‘식물 및 가드닝’ 순위 1~30위(식물 30종)에, 각 식물의 <b>월동 최저온도</b>와 이번 주 내 지역의 <b>가장 추운 밤 예보</b>를 겹쳐 “이 화분을 베란다에 둬도 되는가”를 판정합니다. 슬라이더로 우리 베란다의 밤 최저기온을 바꾸면 판정이 바로 바뀝니다.</p>
  <h2>2. 데이터</h2>
  <ul>
    <li><b>순위·점수·주간 기록·질문·AI 답변</b>: GenRank.com API v2 (한국 지수, <samp>language=ko</samp>), 측정 주 <b>{WEEK}</b> (발표 {WEEK_LABEL}), 방법론 버전 {METHOD}. 아래 경로만 사용했습니다.</li>
  </ul>
  <pre><code>GET /api/v2/runs?language=ko
GET /api/v2/categories/animals-plants?language=ko
GET /api/v2/categories/animals-plants/rankings?language=ko&amp;limit=100
GET /api/v2/categories/animals-plants/questions?language=ko&amp;limit=50
GET /api/v2/categories/animals-plants/history?language=ko&amp;weeks=10&amp;top=30
GET /api/v2/questions/{{slug}}/results?language=ko   (질문 {DISC['questions']}개)</code></pre>
  <ul>
    <li><b>기상 예보</b>: <a href="https://open-meteo.com/" rel="noopener" target="_blank">Open-Meteo</a> 무료 예보(향후 7일, <samp>Asia/Seoul</samp>). 사이트를 만들 때 받아 정적으로 저장하며, 표에 ‘예보 최저’로 표시합니다.</li>
    <li><b>월동 최저온도</b>: 영국왕립원예협회(RHS) 내한성 등급 구간의 가장 낮은 값입니다(H1A &gt;15°C, H1B 10~15°C, H1C 5~10°C, H2 1~5°C, H3 −5~1°C, H4 −10~−5°C, H5 −15~−10°C). 품종별 근거는 아래 표와 출처 링크에 있습니다.</li>
    <li><b>AI 답변 분석</b>: 질문 {DISC['questions']}개 × 답변 {DISC['responses']}편(6개 AI)의 원문에서 ‘겨울·월동·추위·한파·영하·찬바람·저온’이 나온 답변과, 온도 숫자(<samp>10℃</samp>, <samp>5도</samp> 등)가 나온 답변을 셌습니다. 이번 주 결과: 겨울 언급 {DISC['winter_mentions']}편 · 온도 숫자 언급 {DISC['temp_number_mentions']}편.</li>
  </ul>
  <h2>3. 판정 규칙</h2>
  <p>베란다의 밤 최저기온 <i>T</i>가</p>
  <ul>
    <li><b>T ≤ 월동 최저온도 − 2°C</b> → <span class="verdict danger">들이세요</span> (얼어 죽을 가능성이 큼)</li>
    <li><b>월동 최저온도 − 2°C &lt; T ≤ 월동 최저온도 + 2°C</b> → <span class="verdict warn">경계 — 들일 준비</span></li>
    <li><b>T &gt; 월동 최저온도 + 2°C</b> → <span class="verdict ok">베란다 OK</span></li>
  </ul>
  <p>기본값은 도시의 이번 주(향후 7일) 예보 최저입니다. ‘밀폐 베란다(예보 +4°C)’, ‘거실 안쪽(15°C)’은 사용자가 슬라이더로 직접 맞춰 보라고 둔 예시값이지 측정값이 아닙니다.</p>
  <h2>4. 한계</h2>
  <ul>
    <li>RHS 등급은 영국 기준의 <b>노지(또는 유리온실) 월동 한계</b>입니다. 화분은 노지보다 약하고, 밀폐 베란다·바람·물 주기·화분 크기에 따라 실제 피해 온도는 달라집니다. 이 표는 ‘들일지 말지’의 보수적인 기준으로만 쓰세요.</li>
    <li>GenRank.com 순위에는 같은 식물이 다른 이름으로 여러 번 오릅니다(예: 인도고무나무·고무나무·고무나무류, 몬스테라·몬스테라 델리시오사, 녹보수·해피트리). 순위를 그대로 지키기 위해 합치지 않고 각각의 항목으로 두었으며, 표에도 그 사실을 적었습니다.</li>
    <li>예보는 빌드 시점의 Open-Meteo 예보이며, 이후 날씨는 바뀔 수 있습니다.</li>
    <li>이 사이트는 GenRank.com이 운영하지 않습니다. 데이터 출처 표기: <b>Source: GenRank.com</b>.</li>
  </ul>
  <h2>5. 이번 주 도시별 예보 최저 (Open-Meteo, 빌드 시점)</h2>
  <div class="tablewrap"><table>
    <thead><tr><th>도시</th><th>이번 주 최저</th><th>가장 추운 날</th><th>7일 최저</th></tr></thead>
    <tbody>{city_rows}</tbody>
  </table></div>
  <h2>6. 월동 최저온도 표 (30종)</h2>
  <div class="tablewrap"><table>
    <thead><tr><th>순위</th><th>식물</th><th>학명</th><th>월동 최저</th><th>RHS</th></tr></thead>
    <tbody>{cold_rows}</tbody>
  </table></div>
  <h2>7. 출처</h2>
  <ul>{srcs}</ul>
  <h2>8. 키와 갱신</h2>
  <p>GenRank.com API 키는 저장소와 화면 어디에도 들어 있지 않습니다. 수집 스크립트(<samp>scripts/fetch.py</samp>)가 빌드 환경의 환경변수 <samp>GENRANK_API_KEY</samp>로만 읽고, 그 결과인 공개 데이터(<samp>data/snapshot.json</samp>)만 저장소에 남습니다. 갱신은 매주 일요일(한국 시간) 새 측정 주가 나오면 <samp>.github/workflows/refresh.yml</samp>이 다시 읽어 정적 페이지를 새로 만듭니다.</p>
</div>"""
    return path, head(title, desc, path, og) + body + FOOT


# ---------------------------------------------------------------- css / js

CSS = r"""
:root{
  --paper:#F2EDE2; --paper2:#E9E2D3; --snow:#FBFAF6;
  --ink:#17241C; --soft:#45534A; --faint:#6C766E;
  --line:#C8BFAE; --line2:#DCD4C4;
  --moss:#3F5D45; --leaf:#5E7D4F;
  --frost:#4F7284; --coldfill:#C46A4B; --coldline:#B3452C;
  --warn:#9A6B1E; --ok:#3F6B45;
  --serif:"Noto Serif KR",Georgia,"Nanum Myeongjo",serif;
  --sans:"Noto Sans KR",system-ui,-apple-system,"Apple SD Gothic Neo",sans-serif;
}
*{box-sizing:border-box}
html{font-size:17px;-webkit-text-size-adjust:100%}
body{margin:0;background:var(--paper);color:var(--ink);font-family:var(--sans);line-height:1.72;letter-spacing:-.01em;
  background-image:radial-gradient(rgba(23,36,28,.025) 1px,transparent 1px);background-size:3px 3px}
a{color:var(--moss);text-underline-offset:3px;text-decoration-thickness:1px}
a:hover{color:var(--coldline)}
.wrap{max-width:860px;margin:0 auto;padding:0 20px}
.skip{position:absolute;left:-999px}
.skip:focus{left:8px;top:8px;background:var(--snow);padding:6px 10px;z-index:9}
.top{border-bottom:1px solid var(--ink);background:var(--paper)}
.top-in{display:flex;align-items:baseline;justify-content:space-between;padding:14px 20px}
.brand{text-decoration:none;color:var(--ink);display:flex;align-items:baseline;gap:8px}
.brand-word{font-family:var(--serif);font-weight:700;font-size:1.65rem;letter-spacing:.04em}
.brand-sub{font-size:.72rem;color:var(--faint);letter-spacing:.2em}
.nav a{margin-left:16px;font-size:.86rem;text-decoration:none;color:var(--soft)}
.nav a:hover{text-decoration:underline}

.kicker{font-size:.78rem;letter-spacing:.08em;color:var(--faint);margin:0 0 10px}
.hero{padding:40px 0 8px}
.hero.short{padding-bottom:0}
h1{font-family:var(--serif);font-weight:700;font-size:clamp(1.9rem,6.2vw,3rem);line-height:1.24;margin:0 0 16px;letter-spacing:-.02em}
.lead{font-size:1.02rem;color:var(--soft);margin:0 0 8px;max-width:44em}
.lead b{color:var(--ink)}

.chips{display:flex;flex-wrap:wrap;gap:8px;padding:16px 0 4px;border-top:1px solid var(--line)}
.chip{font-size:.84rem;padding:5px 11px;border:1px solid var(--line);border-radius:999px;text-decoration:none;color:var(--soft);background:var(--snow)}
.chip .chip-t{font-variant-numeric:tabular-nums;color:var(--frost);margin-left:3px}
.chip.on{background:var(--ink);border-color:var(--ink);color:var(--paper)}
.chip.on .chip-t{color:#D9CBB0}

.figs{display:grid;grid-template-columns:1fr 1fr;gap:0;margin:22px 0 6px;border-top:2px solid var(--ink);border-bottom:1px solid var(--ink)}
.fig{padding:16px 18px 14px 0}
.fig+.fig{border-left:1px solid var(--line);padding-left:18px}
.fig-k{display:block;font-size:.78rem;color:var(--faint);letter-spacing:.04em}
.fig-v{display:block;font-family:var(--serif);font-weight:700;font-size:clamp(2.1rem,8vw,3.2rem);line-height:1.1;font-variant-numeric:tabular-nums;letter-spacing:-.02em}
.fig-of{font-size:.45em;font-family:var(--sans);font-weight:500;color:var(--soft);letter-spacing:0}
.fig-s{display:block;font-size:.8rem;color:var(--soft)}

.controls{margin:18px 0 8px;padding:16px 18px;background:var(--snow);border:1px solid var(--line)}
.ctl-row{display:flex;justify-content:space-between;align-items:baseline;gap:12px}
.ctl-label{font-size:.86rem;color:var(--soft)}
.ctl-out{font-family:var(--serif);font-weight:700;font-size:1.6rem;font-variant-numeric:tabular-nums;color:var(--frost)}
.range{width:100%;margin:8px 0 4px;accent-color:var(--frost);height:28px}
.presets{display:flex;flex-wrap:wrap;gap:8px;margin:2px 0 8px}
.preset{font:inherit;font-size:.8rem;padding:4px 10px;background:var(--paper);border:1px solid var(--line);border-radius:2px;color:var(--soft);cursor:pointer}
.preset:hover{border-color:var(--ink);color:var(--ink)}
.ctl-note{font-size:.8rem;color:var(--faint);margin:0}

.sec{margin:34px 0 0}
.sec-head{display:flex;flex-wrap:wrap;align-items:baseline;justify-content:space-between;gap:6px;border-bottom:1px solid var(--ink);padding-bottom:8px}
h2{font-family:var(--serif);font-weight:700;font-size:1.35rem;line-height:1.3;margin:34px 0 12px;letter-spacing:-.01em}
.sec-head h2{margin:0}
.sec-note{font-size:.74rem;color:var(--faint);margin:0}
.dotlegend{margin-left:8px;white-space:nowrap}
.dotlegend i{display:inline-block;width:10px;height:10px;border-radius:50%;margin-right:3px;vertical-align:-1px}
.lg-safe{background:var(--moss)} .lg-cold{background:var(--coldfill)} .lg-now{background:var(--ink)}

.rows{list-style:none;margin:0;padding:0}
.row{display:grid;grid-template-columns:1fr auto;grid-template-areas:"main side" "meta meta";gap:2px 14px;padding:13px 0 11px;border-bottom:1px solid var(--line2)}
.row-main{grid-area:main;display:grid;grid-template-columns:2.2em 1fr;grid-template-areas:"rank name" "rank latin";text-decoration:none;color:var(--ink);align-items:baseline}
.row-rank{grid-area:rank;font-family:var(--serif);font-weight:700;font-size:1.05rem;color:var(--faint);font-variant-numeric:tabular-nums}
.row-name{grid-area:name;font-family:var(--serif);font-weight:700;font-size:1.32rem;line-height:1.25}
.row-latin{grid-area:latin;font-size:.78rem;color:var(--faint);font-style:italic}
.row-main:hover .row-name{text-decoration:underline}
.row-side{grid-area:side;display:grid;grid-template-columns:auto 84px auto;align-items:center;gap:9px}
.row-min{font-size:.78rem;color:var(--soft);white-space:nowrap}
.row-min b{font-weight:700;color:var(--frost);font-variant-numeric:tabular-nums}
.row-meta{grid-area:meta;font-size:.76rem;color:var(--faint);display:flex;flex-wrap:wrap;gap:4px 14px;padding-left:calc(2.2em + 4px)}
.row-meta a{white-space:nowrap}
.verdict{font-size:.74rem;font-weight:700;padding:3px 8px;border-radius:2px;white-space:nowrap;letter-spacing:0}
.verdict.danger{background:var(--coldline);color:#FFF6EF}
.verdict.warn{background:#EAD9B4;color:#6B4A10}
.verdict.ok{background:var(--moss);color:#F2F0E4}
.gauge{width:84px;height:12px;display:block}
.g-rail{fill:var(--line2)}
.g-safe{fill:var(--moss)}
.g-cold{fill:var(--coldfill)}
.g-mark{fill:var(--frost)}
.g-now{fill:var(--ink);stroke:var(--snow);stroke-width:.8}

.disc{margin:44px 0 0;padding:22px 20px 18px;background:var(--ink);color:var(--paper)}
.disc h2{color:var(--snow);margin:0 0 14px;font-size:1.32rem}
.disc-nums{display:grid;grid-template-columns:repeat(3,1fr);gap:14px;border-top:1px solid #52605A;border-bottom:1px solid #52605A;padding:14px 0;margin-bottom:14px}
.disc-nums strong{display:block;font-family:var(--serif);font-size:clamp(1.9rem,7vw,2.6rem);line-height:1.1;font-variant-numeric:tabular-nums;color:#E8DCC4}
.disc-nums .zero strong{color:#F0A27F}
.disc-nums span{font-size:.76rem;color:#B9C2BA;display:block;margin-top:2px}
.disc p{color:#D7D2C3;font-size:.94rem;margin:0 0 8px}
.disc p b{color:#F5EEDD}
.disc a{color:#E8DCC4}

.panel{margin:40px 0 0;padding:20px 20px 14px;background:var(--snow);border:1px solid var(--line)}
.panel h2{margin:0 0 6px}
.panel-lead{font-size:.88rem;color:var(--soft);margin:0 0 10px}
.chk-count{font-size:.86rem;margin:0 0 8px;display:flex;align-items:center;gap:12px}
#chk-n{font-family:var(--serif);font-weight:700;font-size:1.3rem}
.btn-ghost{font:inherit;font-size:.78rem;padding:3px 10px;background:transparent;border:1px solid var(--line);color:var(--soft);cursor:pointer}
.chk-list{list-style:none;margin:0;padding:0;columns:2;column-gap:24px}
.chk-list li{break-inside:avoid;padding:4px 0;border-bottom:1px dotted var(--line2)}
.chk-list label{display:flex;align-items:baseline;gap:6px;font-size:.88rem;cursor:pointer}
.chk-list em{font-style:normal;color:var(--faint);font-size:.74rem;margin-left:auto;white-space:nowrap}
.chk-list input{accent-color:var(--moss);width:15px;height:15px}
.chk-list li.done span{text-decoration:line-through;color:var(--faint)}

.links{padding-left:1.1em;margin:8px 0}
.links li{margin:3px 0}
.more{margin-bottom:20px}

.crumb{font-size:.8rem;color:var(--faint);padding:18px 0 0}
.crumb a{color:var(--soft)}
.plant-name{font-size:clamp(2.2rem,8vw,3.4rem);margin-bottom:4px}
.latin{margin:0 0 18px;color:var(--faint);font-style:italic}
.rhs{font-style:normal;font-size:.76rem;border:1px solid var(--line);padding:2px 6px;margin-left:6px;color:var(--soft)}
.plant-figs{display:grid;grid-template-columns:repeat(3,1fr);border-top:2px solid var(--ink);border-bottom:1px solid var(--ink);margin:0 0 14px}
.plant-figs>div{padding:12px 12px 10px 0}
.plant-figs>div+div{border-left:1px solid var(--line);padding-left:12px}
.plant-figs span{display:block;font-size:.74rem;color:var(--faint)}
.plant-figs strong{display:block;font-family:var(--serif);font-size:1.5rem;line-height:1.25;font-variant-numeric:tabular-nums}
.plant-figs small{font-size:.74rem;color:var(--soft)}
.plant-figs .verdict{display:inline-block;font-size:.82rem;font-family:var(--sans)}
.note{font-size:.92rem;color:var(--soft);border-left:3px solid var(--line);padding-left:12px}
.hist{list-style:none;display:flex;flex-wrap:wrap;gap:6px;padding:0;margin:0}
.hist li{display:flex;flex-direction:column;align-items:center;min-width:56px;padding:5px 4px;border:1px solid var(--line2);background:var(--snow);font-size:.74rem}
.hist li span{color:var(--faint)}
.hist li b{font-size:.92rem}
.hist li.na em{color:var(--line);font-style:normal}
.src-links{font-size:.84rem;margin:18px 0 4px}
.back{margin:22px 0 30px;font-size:.88rem}

.question h1{font-size:clamp(1.7rem,5.6vw,2.4rem)}
.ans-list{list-style:none;padding:0;margin:18px 0 0;counter-reset:ans}
.ans{border-top:1px solid var(--line);padding:14px 0 10px}
.ans-head{display:flex;flex-wrap:wrap;align-items:baseline;gap:8px}
.ans-head strong{font-family:var(--serif);font-size:1.06rem}
.ans-status{font-size:.72rem;color:var(--faint)}
.tags{margin-left:auto;display:flex;gap:5px;flex-wrap:wrap}
.tag{font-size:.7rem;padding:1px 6px;border:1px solid var(--line);color:var(--soft)}
.tag.t-w{border-color:var(--frost);color:var(--frost)}
.tag.t-t{background:var(--coldline);color:#FFF6EF;border-color:var(--coldline)}
.tag.t-n{color:var(--faint)}
.ex{margin:8px 0 4px;padding:6px 12px;border-left:3px solid var(--frost);background:var(--snow);font-size:.88rem;color:var(--soft)}
details{margin-top:6px}
summary{font-size:.8rem;color:var(--moss);cursor:pointer}
.ans-text{white-space:pre-wrap;font-size:.86rem;background:var(--snow);border:1px solid var(--line2);padding:12px;margin-top:6px;max-height:26em;overflow:auto;line-height:1.65}
.rankline{display:flex;flex-wrap:wrap;gap:6px 14px;padding-left:0;list-style:none;font-size:.88rem}
.qlist{list-style:none;padding:0;margin:16px 0 30px}
.qcard{border-top:1px solid var(--line);padding:14px 0 10px}
.qtext{font-family:var(--serif);font-size:1.22rem;font-weight:700;color:var(--ink);text-decoration:none}
.qcard p{font-size:.8rem;color:var(--faint);margin:4px 0 0}

.about h1{font-size:clamp(1.9rem,6vw,2.6rem)}
.about h2{font-size:1.15rem;margin-top:28px}
.about pre{background:var(--snow);border:1px solid var(--line2);padding:12px;overflow:auto;font-size:.78rem}
.about code,samp{font-family:ui-monospace,Menlo,Consolas,monospace;font-size:.86em}
.tablewrap{overflow-x:auto}
table{border-collapse:collapse;width:100%;font-size:.82rem}
th,td{border-bottom:1px solid var(--line2);padding:6px 8px;text-align:left;vertical-align:top}
th{border-bottom:1px solid var(--ink);font-weight:700;white-space:nowrap}

.video video{width:100%;height:auto;display:block;background:#0E1511;border:1px solid var(--line)}
.mobileproof img{max-width:100%;height:auto;display:block;border:1px solid var(--line);background:var(--snow)}
.video-link{font-size:.84rem;margin:8px 0 0}

.moment{font-size:.95rem;color:var(--ink);background:var(--snow);border-left:3px solid var(--frost);padding:8px 12px;margin:0 0 10px}
.group{margin:26px 0 0}
.g-title{font-family:var(--serif);font-size:1.12rem;font-weight:700;margin:0 0 4px;display:flex;align-items:baseline;gap:10px}
.g-count{font-family:var(--serif);font-size:1.5rem;color:var(--coldline)}
#rows-ok + .g-empty,.g-empty{font-size:.86rem;color:var(--faint);margin:4px 0 6px}
.group:last-child .g-count{color:var(--moss)}
.row-add{display:inline-flex;align-items:center;gap:4px;font-size:.76rem;color:var(--soft);cursor:pointer;white-space:nowrap}
.row-add input{accent-color:var(--moss);width:14px;height:14px}
.next-steps{display:flex;flex-wrap:wrap;gap:8px;margin:6px 0 10px}
.btn-ics{display:inline-block;font-size:.8rem;font-weight:700;padding:5px 12px;background:var(--moss);color:#F2F0E4;text-decoration:none;border-radius:2px}
.btn-ics:hover{background:var(--ink);color:#F2F0E4}
.status{margin:34px 0 0;padding:14px 16px;border:1px dashed var(--line);background:var(--snow);font-size:.82rem;color:var(--soft)}
.status p{margin:0 0 6px}
.status-row{display:flex;flex-wrap:wrap;align-items:center;gap:10px}
.status-note{color:var(--faint);font-size:.76rem}
.reload-out{font-weight:700;color:var(--moss)}
.reload-out.err{color:var(--coldline)}
.reload-out.slow{color:var(--warn)}
.foot{margin-top:48px;border-top:1px solid var(--ink);background:var(--paper2);padding:20px 0 28px;font-size:.78rem;color:var(--soft)}
.foot p{margin:0 0 6px}
.foot .src{color:var(--ink)}

@media (max-width:600px){
  html{font-size:16px}
  .wrap{padding:0 16px}
  .figs{grid-template-columns:1fr}
  .fig+.fig{border-left:0;border-top:1px solid var(--line);padding-left:0}
  .row-side{grid-template-columns:auto 64px auto;gap:6px}
  .gauge{width:64px}
  .row-meta{padding-left:0}
  .chk-list{columns:1}
  .plant-figs{grid-template-columns:1fr}
  .plant-figs>div+div{border-left:0;border-top:1px solid var(--line);padding-left:0}
  .disc-nums{gap:8px}
  .ans .tags{margin-left:0}
}
@media print{
  .top,.controls,.chips,.foot,.preset,.btn-ghost,.back,.src-links{display:none!important}
  body{background:#fff}
  .row{page-break-inside:avoid}
}
"""

JS = r"""
(function(){
  var body=document.body;
  var range=document.getElementById('t-range');
  var out=document.getElementById('t-out');
  function fmt(t){var s=Math.abs(t).toFixed(1).replace(/\.0$/,'');return (t<0?'\u2212':'')+s+'\u00b0C';}
  function verdict(t,min){ if(t<=min-2) return ['danger','들이세요']; if(t<=min+2) return ['warn','경계 — 들일 준비']; return ['ok','베란다 OK']; }
  function apply(){
    if(!range) return;
    var t=parseFloat(range.value);
    if(out) out.textContent=fmt(t);
    body.setAttribute('data-t',t);
    var ok=0,warn=0,danger=0;
    var listD=document.getElementById('rows-danger'), listO=document.getElementById('rows-ok');
    var rows=document.querySelectorAll('#board .row');
    Array.prototype.forEach.call(rows,function(li){
      var min=parseFloat(li.getAttribute('data-min'));
      var v=verdict(t,min); var el=li.querySelector('[data-v]');
      if(el){el.className='verdict '+v[0]; el.textContent=v[1];}
      if(v[0]==='ok'){ ok++; if(listO && li.parentNode!==listO) listO.appendChild(li); }
      else { if(v[0]==='warn') warn++; else danger++; if(listD && li.parentNode!==listD) listD.appendChild(li); }
    });
    var cd=document.getElementById('cnt-danger'), co=document.getElementById('cnt-ok');
    if(cd) cd.textContent=(danger+warn); if(co) co.textContent=ok;
    var ed=document.getElementById('empty-danger'), eo=document.getElementById('empty-ok');
    if(ed) ed.hidden=(danger+warn)>0; if(eo) eo.hidden=ok>0;
    var f=document.getElementById('fig-ok'); if(f) f.textContent=ok;
    var n=document.getElementById('fig-note'); if(n) n.textContent='경계 '+warn+'종 · 들어야 함 '+danger+'종';
    var ft=document.getElementById('fig-t'); if(ft) ft.textContent=fmt(t);
  }
  if(range){
    range.addEventListener('input',apply);
    document.querySelectorAll('.preset').forEach(function(b){
      b.addEventListener('click',function(){
        var set=b.getAttribute('data-set');
        var base=parseFloat(range.getAttribute('data-default'));
        range.value = set==='default' ? base : (set==='plus4' ? base + 4 : 15);
        apply();
      });
    });
  }
  // checklist (row & list checkboxes share one store)
  var KEY='woldong-list-v1';
  var store={};
  try{store=JSON.parse(localStorage.getItem(KEY)||'{}')||{}}catch(e){store={}}
  var boxes=document.querySelectorAll('.chk');
  function save(){try{localStorage.setItem(KEY,JSON.stringify(store))}catch(e){}}
  function count(){
    var n=0;
    document.querySelectorAll('.chk').forEach(function(b){ if(b.checked && b.closest('.chk-list')) n++; if(b.checked && b.closest('.row-add')) n=Math.max(n,0); });
    var ids={}; document.querySelectorAll('.chk:checked').forEach(function(b){ids[b.value]=1});
    var el=document.getElementById('chk-n'); if(el) el.textContent=Object.keys(ids).length;
  }
  boxes.forEach(function(b){
    b.checked=!!store[b.value];
    if(b.closest('li')) b.closest('li').classList.toggle('done',b.checked);
    b.addEventListener('change',function(){
      if(b.checked) store[b.value]=1; else delete store[b.value];
      document.querySelectorAll('.chk').forEach(function(o){
        if(o.value===b.value && o!==b){ o.checked=b.checked; if(o.closest('li')) o.closest('li').classList.toggle('done',b.checked); }
      });
      if(b.closest('li')) b.closest('li').classList.toggle('done',b.checked);
      save(); count();
    });
  });
  count();
  var pr=document.getElementById('chk-print'); if(pr) pr.addEventListener('click',function(){window.print();});
  // data status: 저장된 스냅샷 다시 읽기 (느림/실패/성공 상태를 화면에 보여 준다)
  var rb=document.getElementById('reload-btn'), ro=document.getElementById('reload-out');
  if(rb && ro){
    rb.addEventListener('click',function(){
      ro.className='reload-out'; ro.textContent='불러오는 중…';
      var slow=setTimeout(function(){ ro.className='reload-out slow'; ro.textContent='응답이 느립니다 — 저장된 스냅샷을 계속 보여 줍니다.'; }, 1500);
      var ctrl = window.AbortController ? new AbortController() : null;
      var to = ctrl ? setTimeout(function(){ ctrl.abort(); }, 6000) : null;
      fetch('data/snapshot.json', {cache:'no-store', signal: ctrl ? ctrl.signal : undefined})
        .then(function(r){ if(!r.ok) throw new Error('HTTP '+r.status); return r.json(); })
        .then(function(d){
          clearTimeout(slow); if(to) clearTimeout(to);
          if(!d || !d.week_start) throw new Error('empty');
          ro.className='reload-out'; ro.textContent='성공 — 측정 주 '+d.week_start+' (수집 '+d.fetched_at+') 저장본을 읽었습니다.';
        })
        .catch(function(e){
          clearTimeout(slow); if(to) clearTimeout(to);
          ro.className='reload-out err'; ro.textContent='불러오지 못했습니다('+e.message+') — 화면은 저장된 스냅샷을 계속 보여 줍니다.';
        });
    });
  }
})();
"""

ROBOTS = f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}/sitemap.xml\n"
FAVICON = '''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64"><rect width="64" height="64" rx="10" fill="#17241C"/><path d="M32 52V22" stroke="#E8DCC4" stroke-width="3"/><path d="M32 30c-9 0-15-5-16-13 9-1 15 4 16 13z" fill="#E8DCC4"/><path d="M32 38c9 0 15-5 16-13-9-1-15 4-16 13z" fill="#9DB7C4"/><rect x="24" y="52" width="16" height="4" fill="#E8DCC4"/></svg>'''


def og_image(path, kicker, title, sub):
    """1200x630 OG 이미지 (PIL)."""
    from PIL import Image, ImageDraw, ImageFont
    W, H = 1200, 630
    paper = (242, 237, 226)
    ink = (23, 36, 28)
    soft = (69, 83, 74)
    frost = (79, 114, 132)
    line = (200, 191, 174)
    img = Image.new("RGB", (W, H), paper)
    d = ImageDraw.Draw(img)
    serif = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
    sans = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"
    f_brand = ImageFont.truetype(serif, 54)
    f_kick = ImageFont.truetype(sans, 24)
    f_title = ImageFont.truetype(serif, 58)
    f_sub = ImageFont.truetype(sans, 26)
    # frame lines
    d.line([(70, 70), (1130, 70)], fill=ink, width=2)
    d.line([(70, 560), (1130, 560)], fill=line, width=2)
    d.text((70, 84), "월동", font=f_brand, fill=ink)
    d.text((190, 104), "越冬 · GenRank.com 식물 및 가드닝", font=f_kick, fill=soft)
    d.text((70, 170), kicker, font=f_kick, fill=frost)
    # wrap title into max 2 lines by length
    def wrap(txt, font, maxw):
        lines = []
        cur = ""
        for ch in txt:
            if d.textlength(cur + ch, font=font) > maxw and cur:
                lines.append(cur)
                cur = ch
            else:
                cur += ch
        if cur:
            lines.append(cur)
        return lines[:3]
    y = 214
    for ln in wrap(title, f_title, 1040):
        d.text((70, y), ln, font=f_title, fill=ink)
        y += 74
    for ln in wrap(sub, f_sub, 1040):
        d.text((70, y + 14), ln, font=f_sub, fill=soft)
        y += 36
    # mini thermometer rail
    x0, x1, yy = 70, 1130, 596
    d.rectangle([x0, yy, x1, yy + 3], fill=line)
    d.rectangle([x0, yy, x0 + 300, yy + 3], fill=frost)
    os.makedirs(os.path.dirname(path), exist_ok=True)
    img.save(path, optimize=True)


def main():
    dist = "dist"
    if os.path.exists(dist):
        shutil.rmtree(dist)
    os.makedirs(dist, exist_ok=True)
    os.makedirs(os.path.join(dist, "static"), exist_ok=True)
    with open(os.path.join(dist, "static", "style.css"), "w", encoding="utf-8") as f:
        f.write(CSS)
    with open(os.path.join(dist, "static", "app.js"), "w", encoding="utf-8") as f:
        f.write(JS)
    with open(os.path.join(dist, "static", "favicon.svg"), "w", encoding="utf-8") as f:
        f.write(FAVICON)
    if os.path.exists("static/demo.mp4"):
        shutil.copy("static/demo.mp4", os.path.join(dist, "demo.mp4"))
    if os.path.exists("static/mobile-390.png"):
        shutil.copy("static/mobile-390.png", os.path.join(dist, "static", "mobile-390.png"))

    pages = []  # (path, html)
    og_jobs = []

    # home
    path, html_ = city_page(CITY0, True)
    pages.append((path, html_))
    og_jobs.append(("og/home.png", "이번 주 서울 베란다 · " + WEEK, f"이번 주 서울 {temp_txt(round(CITY0['week_min']))}, 베란다에서 겨울을 나는 AI 추천 식물", "GenRank.com 식물 및 가드닝 1~30위 × 월동 최저온도 × 이번 주 최저기온"))

    for c in CITIES[1:]:
        path, html_ = city_page(c, False)
        pages.append((path, html_))
        og_jobs.append((f"og/city-{c['slug']}.png", f"{c['name']} · 이번 주 최저 {temp_txt(round(c['week_min']))}", f"{c['name']} 베란다에서 겨울을 나는 AI 추천 식물", "GenRank.com 식물 및 가드닝 1~30위 × 월동 최저온도 × 이번 주 최저기온"))

    for p in PLANT_ORDER:
        path, html_ = plant_page(p)
        pages.append((path, html_))
        og_jobs.append((f"og/plant-{p['id']}.png", f"GenRank.com 식물 {p['rank']}위 · {WEEK} 측정 주", f"{p['name']} — 월동 최저 {temp_txt(p['min_c'])}", f"{p['latin']} · RHS {p['rhs']} · {p['score']:.1f}점"))

    for qr in QRESULTS:
        path, html_ = question_page(qr)
        pages.append((path, html_))
        q = qr["question"]
        an = qr.get("_analysis", [])
        tc = sum(1 for a in an if a["mentions_temp_number"])
        wc = sum(1 for a in an if a["mentions_winter"])
        og_jobs.append((f"og/q-{q['slug']}.png", f"GenRank.com 질문 · {WEEK} 측정 주", f"“{q['text']}”", f"AI 답변 {len(an)}편 · 겨울 {wc}편 · 온도 숫자 {tc}편"))

    path, html_ = questions_index()
    pages.append((path, html_))
    og_jobs.append(("og/questions.png", f"GenRank.com 식물 질문 {len(QRESULTS)}개 · {WEEK}", f"AI 답변 {DISC['responses']}편 중 온도 숫자를 말한 답 {DISC['temp_number_mentions']}편", "겨울은 말하지만 몇 도까지 버티는지는 말하지 않는다"))

    path, html_ = about_page()
    pages.append((path, html_))
    og_jobs.append(("og/about.png", "방법·출처·한계", "월동 — 방법·출처·한계", "GenRank.com API v2 · Open-Meteo · RHS 내한성 등급"))

    # write html
    for path, html_ in pages:
        if path == "/":
            fp = os.path.join(dist, "index.html")
        else:
            fp = os.path.join(dist, path.strip("/"), "index.html")
        os.makedirs(os.path.dirname(fp), exist_ok=True)
        with open(fp, "w", encoding="utf-8") as f:
            f.write(html_)

    # 휴대전화 화면 확인용 페이지 (390px iframe 두 개)
    os.makedirs(os.path.join(dist, "mobile"), exist_ok=True)
    mobile_html = f"""<!doctype html><html lang="ko"><head><meta charset="utf-8"><title>휴대전화 화면 — 월동</title>
<meta name="robots" content="noindex"><link rel="stylesheet" href="{SITE_URL}/static/style.css"></head>
<body><div class="wrap" style="padding-top:20px"><h1 style="font-size:1.6rem">휴대전화 화면 (390 × 844)</h1>
<p class="sec-note">아래는 이 사이트의 실제 화면을 390px 폭으로 띄운 것입니다.</p>
<div style="display:flex;gap:24px;flex-wrap:wrap">
<iframe src="{SITE_URL}/" width="390" height="844" style="border:1px solid #C8BFAE;background:#F2EDE2" title="홈 모바일"></iframe>
<iframe src="{SITE_URL}/city/jeju/" width="390" height="844" style="border:1px solid #C8BFAE;background:#F2EDE2" title="제주 모바일"></iframe>
</div></div></body></html>"""
    with open(os.path.join(dist, "mobile", "index.html"), "w", encoding="utf-8") as f:
        f.write(mobile_html)

    with open(os.path.join(dist, "woldong_calendar.ics"), "w", encoding="utf-8") as f:
        f.write(ics_text())
    os.makedirs(os.path.join(dist, "data"), exist_ok=True)
    for fn in ("snapshot.json", "weather.json"):
        if os.path.exists(os.path.join("data", fn)):
            shutil.copy(os.path.join("data", fn), os.path.join(dist, "data", fn))

    # 404 (single page)
    with open(os.path.join(dist, "404.html"), "w", encoding="utf-8") as f:
        f.write(pages[0][1])

    # sitemap + robots
    urls = "".join(
        f"<url><loc>{SITE_URL}{('/' if p == '/' else p)}</loc><changefreq>weekly</changefreq><priority>{'1.0' if p == '/' else '0.7'}</priority></url>"
        for p, _ in pages)
    with open(os.path.join(dist, "sitemap.xml"), "w", encoding="utf-8") as f:
        f.write('<?xml version="1.0" encoding="UTF-8"?><urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">' + urls + "</urlset>")
    with open(os.path.join(dist, "robots.txt"), "w", encoding="utf-8") as f:
        f.write(ROBOTS)

    # og images
    for rel, kick, title, sub in og_jobs:
        og_image(os.path.join(dist, rel), kick, title, sub)

    # .nojekyll
    open(os.path.join(dist, ".nojekyll"), "w").close()

    print("pages:", len(pages), "| og:", len(og_jobs))
    print("titles sample:", [p for p, _ in pages[:6]])


if __name__ == "__main__":
    main()
