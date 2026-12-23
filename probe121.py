# 임시 시험 121차(병합하지 않음 · PR 전에 지움) — 브룩스 일본 공식몰 brooksrunning.co.jp HTTP 401 원인 확인(공개 상품 주소만 · robots.txt 지킴)
import re, time, html, urllib.parse
import requests
import price_fetch as pf

H = "https://brooksrunning.co.jp"
UAS = [("지금 이름", pf.HDR), ("11-23 전 이름", dict(pf.HDR, **{"User-Agent": pf.OLD_UA}))]
PATHS = ["/", "/password", "/products/brm4933-blk.json", "/products/brm4933-blk", "/products.json?limit=1", "/collections/all"]
MARK = re.compile(r"password|storefront|opening soon|coming soon|maintenance|メンテナンス|リニューアル|閉店|終了|移転|closed|unavailable", re.I)


def show(tag, r):
    h = r.headers
    ct = h.get("Content-Type", "")
    body = r.text if ("text" in ct or "json" in ct or not ct) else ""
    t = re.search(r"<title[^>]*>(.*?)</title>", body, re.S | re.I)
    vis = re.sub(r"\s+", " ", html.unescape(re.sub(r"<script.*?</script>|<style.*?</style>|<[^>]+>", " ", body, flags=re.S | re.I))).strip()
    print(f"[{tag}] HTTP {r.status_code} · {len(r.content)}B · {ct[:40]}"
          + (f" · Location {h.get('Location')}" if h.get("Location") else "")
          + f" · server {h.get('server', '-')} · x-shopify-stage {h.get('x-shopify-stage', '-')} · powered-by {h.get('powered-by', h.get('x-powered-by', '-'))}"
          + f" · www-authenticate {h.get('WWW-Authenticate', '-')}")
    if t:
        print(f"    title: {re.sub(chr(10), ' ', t.group(1)).strip()[:150]}")
    ms = sorted(set(m.group(0).lower() for m in MARK.finditer(body)))
    print(f"    표식: {', '.join(ms[:12]) or '없음'}")
    print(f"    본문 앞: {(vis or body)[:400]}")


print("robots.txt:")
try:
    rr = requests.get(H + "/robots.txt", headers=pf.HDR, timeout=25, allow_redirects=False)
    print(f"  HTTP {rr.status_code} · {len(rr.content)}B")
    print("  " + "\n  ".join(rr.text.splitlines()[:25]))
except Exception as e:
    print("  오류", type(e).__name__, str(e)[:150])
time.sleep(3)
for nm, hdr in UAS:
    for p in PATHS:
        if nm != "지금 이름" and p not in ("/", "/products/brm4933-blk.json"):
            continue
        u = H + p
        ok, why = pf.robots_ok(u)
        if not ok:
            print(f"[{nm} {p}] robots.txt가 막음 — {why}"); continue
        try:
            r = requests.get(u, headers=hdr, timeout=25, allow_redirects=False)
            show(f"{nm} {p}", r)
            loc = r.headers.get("Location")
            if loc and 300 <= r.status_code < 400:
                time.sleep(3)
                u2 = urllib.parse.urljoin(u, loc)
                if pf.robots_ok(u2)[0]:
                    show(f"{nm} {p} → {u2[:80]}", requests.get(u2, headers=hdr, timeout=25, allow_redirects=False))
        except Exception as e:
            print(f"[{nm} {p}] 오류 {type(e).__name__}: {str(e)[:150]}")
        time.sleep(3)
for h2 in ("https://www.brooksrunning.co.jp/",):
    try:
        if pf.robots_ok(h2)[0]:
            show(h2, requests.get(h2, headers=pf.HDR, timeout=25, allow_redirects=False))
        else:
            print(h2, "robots.txt가 막음")
    except Exception as e:
        print(h2, "오류", type(e).__name__, str(e)[:150])
