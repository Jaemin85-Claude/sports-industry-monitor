# 임시 시험(병합 안 함 · PR 전에 지움): 114차 — 뮬라웨어 국내 공식몰 접속 상태(요청 3번 · 우리 봇 이름 · 우회 없음) — 공개 주소만이라 결과를 그대로 찍음
import os, time, urllib.request, json
import price_fetch as pf
out = {"task": os.environ.get("PROBE_TASK")}
try:
    ip = json.loads(urllib.request.urlopen("https://api.github.com/meta", timeout=10).read())   # 서버 위치는 찍지 않음(필요 없음)
except Exception:
    pass
for u in ("https://www.mulawear.co.kr/robots.txt", "https://www.mulawear.co.kr/", "https://www.mulawear.co.kr/product/detail.html?product_no=4673"):
    req = urllib.request.Request(u, headers={"User-Agent": pf.UA, "Accept-Language": "ko-KR,ko;q=0.9"})
    try:
        with urllib.request.urlopen(req, timeout=20) as r:
            b = r.read(4000).decode("utf-8", "replace")
            out[u[-40:]] = [r.status, len(b), ("block_state" in b) or ("차단" in b)]
    except urllib.error.HTTPError as e:
        b = e.read(3000).decode("utf-8", "replace")
        out[u[-40:]] = [e.code, len(b), b[:300].replace("\n", " ")]
    except Exception as e:
        out[u[-40:]] = [type(e).__name__, str(e)[:120]]
    time.sleep(4)
print("RESULT", json.dumps(out, ensure_ascii=False))
