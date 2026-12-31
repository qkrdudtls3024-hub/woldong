#!/usr/bin/env python3
"""deed.page manifest 업로드 (4MB 초과 사이트용). dist/ 전체를 woldong 슬러그로 게시."""
import hashlib
import json
import mimetypes
import os
import sys
import urllib.request

DIST = "/workspace/12-31-genrank-2027/repo/dist"
SLUG = "woldong"
TOKEN = open("/workspace/.config/deed-page/token").read().strip()
BASE = "https://deed.page"

CT = {".html": "text/html; charset=utf-8", ".css": "text/css; charset=utf-8",
      ".js": "text/javascript; charset=utf-8", ".json": "application/json",
      ".png": "image/png", ".svg": "image/svg+xml", ".xml": "application/xml",
      ".txt": "text/plain; charset=utf-8", ".mp4": "video/mp4"}


def req(method, url, data=None, headers=None):
    h = {"Authorization": "Bearer " + TOKEN, "X-Client": "PickleAgent"}
    if headers:
        h.update(headers)
    r = urllib.request.Request(url, data=data, headers=h, method=method)
    with urllib.request.urlopen(r, timeout=120) as resp:
        return resp.status, json.loads(resp.read().decode("utf-8"))


def main():
    files = []
    for root, _, names in os.walk(DIST):
        for n in names:
            fp = os.path.join(root, n)
            rel = os.path.relpath(fp, DIST).replace(os.sep, "/")
            body = open(fp, "rb").read()
            ext = os.path.splitext(n)[1].lower()
            files.append({"path": rel, "sha256": hashlib.sha256(body).hexdigest(),
                          "size": len(body), "content_type": CT.get(ext, "application/octet-stream")})
            if rel == "demo.mp4":
                mp4_path = fp
    manifest = {"slug": SLUG, "merge": False, "client": "PickleAgent", "files": files}
    print("files", len(files), "bytes", sum(f["size"] for f in files))
    st, plan = req("POST", BASE + "/v1/uploads", json.dumps(manifest).encode(),
                   {"Content-Type": "application/json"})
    print("plan", st, "session", plan.get("session"), "missing", len(plan.get("missing", [])),
          "present", len(plan.get("present", [])))
    for m in plan.get("missing", []):
        if m.get("stored"):
            continue
        path = m["paths"][0]
        fp = os.path.join(DIST, path)
        body = open(fp, "rb").read()
        up = m["upload"]
        hdrs = dict(up.get("headers") or {})
        hdrs.setdefault("Content-Type", m.get("content_type", "application/octet-stream"))
        put = urllib.request.Request(up["url"], data=body, headers=hdrs, method=up.get("method", "PUT"))
        with urllib.request.urlopen(put, timeout=300) as resp:
            print("  put", path, resp.status, len(body))
    st, fin = req("POST", plan["finalize_url"], b"", {"Content-Type": "application/json"})
    print("finalize", st, {k: fin.get(k) for k in ("ok", "url", "slug", "version", "bytes", "files", "code", "message")})


if __name__ == "__main__":
    main()
