#!/usr/bin/env python3
"""월동 시연 영상 제작 — 브라우저 캡처 PNG + PIL 프레임 합성 → ffmpeg MP4 (1280x720, 24fps)."""
import os
import subprocess
from PIL import Image, ImageDraw, ImageFont

W, H = 1280, 720
FPS = 24
SH_SHOW_H = 630          # 화면 캡처가 차지하는 높이 (하단 90px는 종이 여백)
BROWSER = "/workspace/browser"
OUT = "/workspace/12-31-genrank-2027/demo_video.mp4"

PAPER = (242, 237, 226)
INK = (23, 36, 28)
SOFT = (69, 83, 74)
FAINT = (108, 118, 110)
LINE = (200, 191, 174)
FROST = (79, 114, 132)
COLD = (179, 69, 44)

SERIF = "/usr/share/fonts/pickle-hwp/NotoSerifCJKkr-Regular.ttf"
SANS = "/usr/share/fonts/pickle-hwp/NotoSansCJKkr-Regular.ttf"

f_brand_big = ImageFont.truetype(SERIF, 146)
f_serif_l = ImageFont.truetype(SERIF, 64)
f_serif_m = ImageFont.truetype(SERIF, 46)
f_serif_s = ImageFont.truetype(SERIF, 34)
f_sans_m = ImageFont.truetype(SANS, 30)
f_sans_s = ImageFont.truetype(SANS, 22)
f_sans_xs = ImageFont.truetype(SANS, 18)
f_sub = ImageFont.truetype(SANS, 27)

sub_cache = {}
def sub_img(text, maxw=1160):
    key = (text, maxw)
    if key in sub_cache:
        return sub_cache[key]
    # wrap by measuring
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur); cur = ""; continue
        if ImageDraw.Draw(Image.new("RGB", (10, 10))).textlength(cur + ch, font=f_sub) > maxw and cur:
            lines.append(cur); cur = ch
        else:
            cur += ch
    if cur:
        lines.append(cur)
    lh = 38
    pad = 18
    w = int(max(ImageDraw.Draw(Image.new("RGB", (10, 10))).textlength(l, font=f_sub) for l in lines)) + pad * 2
    h = lh * len(lines) + pad * 2 - 6
    img = Image.new("RGBA", (w, h), (0, 0, 0, 0))
    d = ImageDraw.Draw(img)
    d.rectangle([0, 0, w - 1, h - 1], fill=(23, 36, 28, 235))
    for i, l in enumerate(lines):
        d.text((pad, pad - 4 + i * lh), l, font=f_sub, fill=(245, 240, 228, 255))
    sub_cache[key] = img
    return img


def base_screen(path):
    im = Image.open(path).convert("RGB")
    # 1.05x of 1280x630
    return im.resize((1344, 661), Image.LANCZOS)


def frame_for(scene, t):
    """scene: dict(kind, img, dur, subs, zto, label). 반환: 1280x720 RGB Image."""
    dur = scene["dur"]
    p = max(0.0, min(1.0, t / dur))
    canvas = Image.new("RGB", (W, H), PAPER)
    if scene["kind"] == "shot":
        src = scene["img"]
        z = 1.0 + (scene.get("zto", 0.05)) * p
        cw, ch = int(1344 / z), int(661 / z)
        ox = int((1344 - cw) * 0.5)
        oy = int((661 - ch) * 0.5)
        crop = src.crop((ox, oy, ox + cw, oy + ch)).resize((W, SH_SHOW_H), Image.LANCZOS)
        canvas.paste(crop, (0, 0))
    elif scene["kind"] == "card":
        d = ImageDraw.Draw(canvas)
        d.line([(80, 86), (W - 80, 86)], fill=INK, width=2)
        d.line([(80, 566), (W - 80, 566)], fill=LINE, width=2)
        if scene.get("big"):
            d.text((80, 118), scene["big"], font=f_brand_big, fill=INK)
            d.text((80, 300), "越冬", font=f_sans_s, fill=FAINT)
            y = 372
        else:
            d.text((80, 104), "월동", font=f_serif_l, fill=INK)
            d.text((236, 126), "越冬", font=f_sans_s, fill=FAINT)
            d.text((80, 200), scene["title"], font=f_serif_m, fill=INK)
            y = 292
        for i, ln in enumerate(scene["lines"]):
            fnt = f_sans_m if i == 0 else f_sans_s
            d.text((80, y), ln, font=fnt, fill=SOFT if i == 0 else FAINT)
            y += 52 if i == 0 else 38
    # bottom strip
    d = ImageDraw.Draw(canvas)
    d.line([(0, 668), (W, 668)], fill=INK, width=1)
    d.text((24, 684), "월동 · woldong.deed.page · Source: GenRank.com · GenRank.com 2026-12-27 측정 주", font=f_sans_xs, fill=SOFT)
    if scene.get("label"):
        tw = d.textlength(scene["label"], font=f_sans_xs)
        d.text((W - 24 - tw, 684), scene["label"], font=f_sans_xs, fill=FAINT)
    # subtitle
    for (t0, t1, text) in scene.get("subs", []):
        if t0 <= t < t1:
            si = sub_img(text)
            x = 40
            y = 630 - si.height
            canvas.paste(si, (x, y), si)
    return canvas


def main():
    shots = {
        "home": f"{BROWSER}/demo2-01-home-2026-12-31-200614.png",
        "room15": f"{BROWSER}/demo2-03-room15-2026-12-31-200729.png",
        "board_danger": f"{BROWSER}/demo2-02-board-danger-2026-12-31-200625.png",
        "board_warn": f"{BROWSER}/demo2-04-board-warn-2026-12-31-200741.png",
        "disc": f"{BROWSER}/demo-04-discovery-2026-12-31-194946.png",
        "check": f"{BROWSER}/demo2-05-checklist-2026-12-31-200751.png",
        "jeju": f"{BROWSER}/demo2-06-jeju-2026-12-31-200803.png",
        "plant": f"{BROWSER}/woldong-plant-olive-2026-12-31-194729.png",
        "question": f"{BROWSER}/demo-07-question-2026-12-31-195328.png",
    }
    scenes = [
        {"kind": "card", "dur": 4.5, "big": "월동", "lines": [
            "AI가 1위로 부른 식물, 이번 주 우리 베란다에서 겨울을 나는가",
            "GenRank.com 공모전 2027 · 개발 트랙 출품작 · woldong.deed.page"],
         "subs": [(0.0, 4.5, "GenRank.com 개발·영상 공모전 2027 — 개발 트랙 출품작 「월동」")]},
        {"kind": "shot", "img": shots["home"], "dur": 9.5, "zto": 0.05, "label": "첫 화면 — 서울",
         "subs": [(0.2, 4.6, "한파 예보가 뜬 밤, 베란다에 화분을 둔 사람이 여는 화면. 서울 1월 1일 −12.7°C."),
                  (4.6, 9.5, "AI가 1위로 부른 식물 30종 중, 베란다에서 겨울을 나는 것은 0종.")]},
        {"kind": "shot", "img": shots["board_danger"], "dur": 6.5, "zto": 0.08, "label": "오늘 밤 들여야 할 화분 30",
         "subs": [(0.2, 6.5, "순위표가 아니라 ‘오늘 밤 들여야 할 화분 30’ — 월동 최저온도와 이번 주 최저를 겹친 판정.")]},
        {"kind": "shot", "img": shots["room15"], "dur": 6.5, "zto": 0.04, "label": "슬라이더 — 거실 안쪽 15°C",
         "subs": [(0.2, 6.5, "우리 베란다가 몇 도인지 슬라이더로 바꾸면 판정이 바로 바뀝니다 — 15°C면 27종 ‘베란다 OK’.")]},
        {"kind": "shot", "img": shots["board_warn"], "dur": 6.0, "zto": 0.05, "label": "두 묶음으로 다시 나뉜 목록",
         "subs": [(0.2, 6.0, "목록이 두 묶음으로 다시 나뉩니다: 들여야 할 화분 3, 베란다에 둬도 되는 화분 27.")]},
        {"kind": "shot", "img": shots["disc"], "dur": 8.0, "zto": 0.03, "label": "발견 — 온도 숫자 0편",
         "subs": [(0.2, 8.0, "AI 답변 24편 중 ‘겨울’이 나온 답은 7편, 몇 도까지 버티는지 숫자를 말한 답은 0편이었습니다.")]},
        {"kind": "shot", "img": shots["jeju"], "dur": 6.0, "zto": 0.04, "label": "도시 — 제주 0.1°C",
         "subs": [(0.2, 6.0, "도시를 바꾸면 — 제주(0.1°C)에서는 올리브와 아이비, 2종이 남습니다.")]},
        {"kind": "shot", "img": shots["plant"], "dur": 6.0, "zto": 0.05, "label": "식물 페이지 — 올리브 나무",
         "subs": [(0.2, 6.0, "식물마다 최근 10주 순위, 월동 최저온도(RHS), GenRank.com 원문 링크.")]},
        {"kind": "shot", "img": shots["question"], "dur": 5.5, "zto": 0.04, "label": "질문 페이지 — AI 답변 전문",
         "subs": [(0.2, 5.5, "질문 페이지엔 AI 6곳의 답변 전문과 ‘겨울·온도 숫자’ 분석.")]},
        {"kind": "shot", "img": shots["check"], "dur": 6.0, "zto": 0.04, "label": "체크리스트 · 알림 캘린더(.ics)",
         "subs": [(0.2, 6.0, "체크한 화분은 한파 밤 알림 캘린더(.ics)와 인쇄 목록으로 이어집니다. 데이터 상태·다시 읽기 버튼도 한 화면에.")]},
        {"kind": "card", "dur": 5.0, "title": "매주 일요일, 새 측정 주로 다시 계산합니다", "lines": [
            "사이트: https://woldong.deed.page",
            "소스: https://github.com/qkrdudtls3024-hub/woldong",
            "데이터 출처: GenRank.com API v2 (2026-12-27 측정 주) · Open-Meteo · RHS"],
         "subs": [(0.0, 5.0, "Source: GenRank.com — AI가 1위로 부른 식물이 이번 주 우리 베란다에서 겨울을 나는가")]},
    ]

    prepared = []
    for sc in scenes:
        if sc["kind"] == "shot":
            sc = dict(sc); sc["img"] = base_screen(sc["img"])
        prepared.append(sc)

    total_frames = sum(int(round(s["dur"] * FPS)) for s in prepared)
    print("total frames", total_frames, "≈", total_frames / FPS, "s")

    cmd = ["ffmpeg", "-y", "-f", "rawvideo", "-pix_fmt", "rgb24", "-s", f"{W}x{H}", "-r", str(FPS),
           "-i", "-", "-c:v", "libx264", "-preset", "medium", "-crf", "21", "-pix_fmt", "yuv420p",
           "-movflags", "+faststart", OUT]
    p = subprocess.Popen(cmd, stdin=subprocess.PIPE, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    n = 0
    for sc in prepared:
        fr = int(round(sc["dur"] * FPS))
        for i in range(fr):
            t = i / FPS
            img = frame_for(sc, t)
            p.stdin.write(img.tobytes())
            n += 1
    p.stdin.close()
    rc = p.wait()
    print("ffmpeg rc", rc, "frames", n, "size", os.path.getsize(OUT) if os.path.exists(OUT) else None)


if __name__ == "__main__":
    main()
