# 월동 — AI가 1위로 부른 식물, 이번 주 우리 베란다에서 겨울을 나는가

> **Source: GenRank.com**
> - 배포(라이브): **https://woldong.deed.page/**
> - 시연 영상(70초, 1280×720, MP4): **https://woldong.deed.page/demo.mp4** (첫 화면 하단에 `<video>`로도 내장)
> - 소스: https://github.com/qkrdudtls3024-hub/woldong

GenRank.com이 이번 주 발표한 **식물 및 가드닝** 순위 1~30위(식물 30종)에
각 식물의 **월동 최저온도**(RHS 내한성 등급)와 **이번 주 우리 동네 최저기온**(Open-Meteo 예보)을 겹쳐,
"이 화분을 베란다에 둬도 되는가"를 판정하는 정적 웹사이트입니다.

- 첫 화면: ‘누가, 언제’ 한 줄(한파 예보 밤, 베란다 화분 주인), 도시별 이번 주 최저기온, 30종 중 베란다에서 겨울을 나는 종 수, 온도 자 위 판정
- 판정판: 순위표가 아니라 **‘오늘 밤 들여야 할 화분’ / ‘베란다에 둬도 되는 화분’ 두 묶음** — 슬라이더를 움직이면 줄이 묶음 사이를 옮겨 다님(빈 묶음 안내 문구 포함)
- 슬라이더: 우리 베란다의 가장 추운 밤 온도를 바꾸면 판정·요약이 바로 바뀜 (JS 없이도 기본 판정은 첫 HTML에 있음)
- 발견: GenRank.com 식물 질문 4개의 AI 답변 24편 중 **‘겨울’이 나온 답 7편, 온도 숫자를 말한 답 0편** — 질문별 답변 전문 페이지
- 체크리스트: 줄에서 바로 ‘들일 목록에 담기’ → 내일 아침 들여놓을 화분(브라우저 localStorage) → **한파 밤·매주 일요일 알림 캘린더(.ics)** 다운로드, 목록 인쇄
- 데이터 상태: 측정 주·수집 시각·다음 측정 주 표시, ‘저장된 스냅샷 다시 읽기’ 버튼(불러오는 중 / 느림 / 성공 / 실패 상태를 화면에 표시)
- 휴대전화 화면: 390×844 실제 화면 캡처(`/mobile/` + 홈 하단 이미지)
- 페이지마다 개별 URL·`title`·`meta description`·`og:image` (46쪽 + sitemap + robots 전체 허용)
- 시연 영상: `demo.mp4` (70초 · 1280×720 · 6.7MB). 브라우저에서 실제 사이트를 조작하며 캡처한 화면(서울 −12.7°C 0/30 → 들여야 할 화분 30 → 슬라이더 15°C 27/30 → 두 묶음 재분류 → 발견 → 제주 2/30 → 식물·질문 페이지 → 체크리스트·.ics)에 자막을 합성. 생성 스크립트 `scripts/make_video.py`.

## 어떻게 쓰나요

1. https://qkrdudtls3024-hub.github.io/woldong/ 를 연다 (모바일 우선).
2. 상단에서 도시를 고르거나, 슬라이더로 우리 베란다의 밤 최저기온을 맞춘다.
3. 성적표에서 "들이세요 / 경계 / 베란다 OK"를 보고, 들일 화분을 체크한다.
4. 각 식물 이름을 누르면 최근 10주 순위·학명·RHS 등급·GenRank.com 원문 링크가 있는 식물 페이지가 나온다.

## 구조

```
scripts/fetch.py      GenRank.com API v2 + Open-Meteo → data/snapshot.json, data/weather.json
scripts/make_video.py 시연 영상(MP4) 프레임 합성 스크립트 (브라우저 캡처 PNG + 자막 → ffmpeg)
scripts/deed_upload.py deed.page manifest 업로드 (4MB 초과 시)
scripts/build.py      data/ + scripts/cold.json → dist/ (정적 HTML 46쪽, og PNG, sitemap, robots)
scripts/cold.json     GenRank 식물 30종의 월동 최저온도 표 (RHS 내한성 등급, 출처 URL 포함)
data/snapshot.json    GenRank.com API 응답 스냅샷 (공개 데이터, 키 없음)
data/weather.json     Open-Meteo 이번 주 예보 (도시 10곳)
.github/workflows/refresh.yml  매주 일요일 01:00 KST 자동 갱신 + GitHub Pages 배포
dist/                 빌드 결과 (배포되는 그대로)
```

## 실행 방법

```bash
pip install pillow
export GENRANK_API_KEY=...        # GenRank.com 계정에서 발급 (저장소에 쓰지 않음)
python3 scripts/fetch.py          # API 9회 호출 (분당 30건 한도에 맞춰 2.2초 간격)
python3 scripts/build.py          # dist/ 생성
# 로컬 미리보기
python3 -m http.server -d dist 8000
```

- `GENRANK_API_KEY`는 **환경변수로만** 읽습니다. 저장소·`data/`·`dist/`·화면 어디에도 키가 들어가지 않으며,
  GitHub Actions에서는 저장소 시크릿 `GENRANK_API_KEY`로 주입합니다.
- 새 측정 주(일요일 00:00 KST 시작)가 나오면 `.github/workflows/refresh.yml`이 `fetch.py` → `build.py` → 데이터·빌드 커밋 → deed.page 배포를 다시 돕니다(저장소 시크릿 `GENRANK_API_KEY`, `DEED_TOKEN`이 있을 때). 수동 갱신은 Actions 탭의 `workflow_dispatch`.
- 배포는 deed.page `woldong` 슬러그(Free, 25MB/사이트). 사이트가 4MB를 넘어 `scripts/deed_upload.py`의 manifest 업로드(POST /v1/uploads → blob PUT → finalize)를 썼습니다.

## 쓴 GenRank.com API 경로 (v2, `language=ko`, 한국 지수)

| 경로 | 쓰임 |
|---|---|
| `GET /api/v2/runs?language=ko` | 최신 완료 측정 주 확인 |
| `GET /api/v2/categories/animals-plants?language=ko` | 카테고리 정보(이름·브랜드 수·대표 3) |
| `GET /api/v2/categories/animals-plants/rankings?language=ko&limit=100` | 주간 순위·점수·지난주 순위 (상위 30 사용) |
| `GET /api/v2/categories/animals-plants/questions?language=ko&limit=50` | 카테고리의 질문 목록 |
| `GET /api/v2/categories/animals-plants/history?language=ko&weeks=10&top=30` | 최근 10주 순위 기록 |
| `GET /api/v2/questions/{slug}/results?language=ko` × 4 | 질문 4개의 AI 답변 전문·답변에 오른 식물 |

측정 주: `data/snapshot.json`의 `week_start` (예: 2026-12-27). 모든 페이지에 측정 주와
각 데이터가 나온 GenRank.com 페이지(카테고리 `/ko-kr/c/animals-plants`, 식물 `/ko-kr/e/{slug}`, 질문 `/ko-kr/q/{slug}`)로 가는 링크를 답니다.

## 외부 데이터

- **기상**: [Open-Meteo](https://open-meteo.com/) 무료 예보 (향후 7일, `Asia/Seoul`). 빌드 시 수집.
- **월동 최저온도**: [RHS Hardiness rating](https://www.rhs.org.uk/advice/rhs-hardiness-rating) 등급 구간의 가장 낮은 값
  (H1A >15°C, H1B 10~15°C, H1C 5~10°C, H2 1~5°C, H3 −5~1°C, H4 −10~−5°C, H5 −15~−10°C)과
  RHS 품종 페이지(팜·호접란·올리브 등). 식물별 근거는 `scripts/cold.json`과 사이트의 “방법·출처” 페이지에 있습니다.

## 판정 규칙

베란다 밤 최저기온 `T`, 월동 최저온도 `M`일 때

- `T ≤ M − 2` → **들이세요** (얼어 죽을 가능성이 큼)
- `M − 2 < T ≤ M + 2` → **경계 — 들일 준비**
- `T > M + 2` → **베란다 OK**

기본값은 도시의 이번 주 예보 최저. ‘밀폐 베란다 +4°C’, ‘거실 안쪽 +15°C’는 사용자가 맞춰 보라고 둔 예시값입니다.

## 한계와 주의

- RHS 등급은 영국 기준 노지 월동 한계입니다. 화분·밀폐 베란다·바람·물 주기에 따라 실제 피해 온도는 다릅니다.
- GenRank.com 순위에는 같은 식물이 다른 이름으로 여러 번 오릅니다(인도고무나무·고무나무·고무나무류 등).
  순위를 그대로 지키기 위해 합치지 않았고, 페이지에 그 사실을 적었습니다.
- 예보는 빌드 시점 기준입니다.
- 이 사이트는 GenRank.com이 운영하지 않습니다. 데이터 출처 표기: **Source: GenRank.com**.

## 안정성

- API 오류·빈 응답: `fetch.py`는 3회 재시도 후 실패 시 이전 스냅샷을 덮어쓰지 않고 종료합니다.
- 무자바스크립트: 모든 내용이 첫 HTML에 있고, 판정은 예보 최저 기준으로 미리 렌더링됩니다.
- 없는 주소는 `404.html`(홈 화면)로 떨어집니다.
