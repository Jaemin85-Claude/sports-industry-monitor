# 임시 시험(병합 안 함 · PR 전에 지움): 149차 — 해양수산부 선박입출항 오픈 API 연결 끊김: 요청 모양 vs 빠른 연속 요청(인증키는 가림 · 결과는 암호화)
import base64, json, os, re, socket, subprocess, tempfile, time, urllib.parse, urllib.robotparser, zlib
from urllib.parse import quote, quote_plus
import requests

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
KEY = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
UA = {"User-Agent": "Mozilla/5.0 (market-monitor logistics)"}


def M(s):
    """인증키 가림 — 주소의 serviceKey 값 전체 · 키 원문·인코딩 꼴 · 잘린 오류 글에 남는 앞부분(10자 넘는 앞자리)까지"""
    s = re.sub(r"(?i)(service_?key=)[^&\s'\"<>)]*", r"\1***", str(s))
    for f in sorted({KEY, quote(KEY, safe=""), quote_plus(KEY)} - {""}, key=len, reverse=True):
        s = s.replace(f, "***")
    if len(KEY) > 12:
        s = re.sub(re.escape(KEY[:10]) + r"[0-9A-Za-z%+/=]*", "***", s)
    return s


def enc_out(obj):
    raw = zlib.compress(json.dumps(obj, ensure_ascii=False, default=str).encode(), 9)
    with tempfile.TemporaryDirectory() as d:
        open(f"{d}/pub.pem", "w").write(PUB)
        open(f"{d}/k", "w").write(os.urandom(32).hex())
        open(f"{d}/p", "wb").write(raw)
        subprocess.run(["openssl", "enc", "-aes-256-cbc", "-pbkdf2", "-salt", "-in", f"{d}/p", "-out", f"{d}/c", "-pass", f"file:{d}/k"], check=True)
        subprocess.run(["openssl", "pkeyutl", "-encrypt", "-pubin", "-inkey", f"{d}/pub.pem", "-pkeyopt", "rsa_padding_mode:oaep",
                        "-pkeyopt", "rsa_oaep_md:sha256", "-in", f"{d}/k", "-out", f"{d}/ek"], check=True)
        ek = base64.b64encode(open(f"{d}/ek", "rb").read()).decode()
        c = base64.b64encode(open(f"{d}/c", "rb").read()).decode()
    print("=== ENC-KEY ==="); print(ek); print("=== ENC-DATA ===")
    for i in range(0, len(c), 1500):
        print(c[i:i + 1500])
    print("=== ENC-END ===")


def tcp(host, port=443):
    t0 = time.time()
    try:
        socket.create_connection((host, port), timeout=6).close()
        return f"ok {time.time() - t0:.1f}s"
    except Exception as e:
        return f"{type(e).__name__} {time.time() - t0:.1f}s"


def call(url, params, headers=None, timeout=25, key_first=False):
    p = ({"serviceKey": KEY, **params} if key_first else {**params, "serviceKey": KEY})
    t0 = time.time()
    try:
        r = requests.get(url, params=p, headers={**UA, **(headers or {})}, timeout=timeout)
        return {"st": r.status_code, "s": round(time.time() - t0, 1), "ct": r.headers.get("content-type"), "body": M(r.text[:500])}
    except Exception as e:
        return {"err": M(f"{type(e).__name__}: {str(e)[:200]}"), "s": round(time.time() - t0, 1)}


def main():
    o = {"task": os.environ.get("PROBE_TASK"), "key_len": len(KEY)}
    try:
        ip = requests.get("https://api.ipify.org", timeout=8).text.strip()
        o["ip"] = ".".join(ip.split(".")[:2]) + ".x.x"
    except Exception:
        o["ip"] = "?"
    o["tcp"] = {h: tcp(h) for h in ("apis.data.go.kr", "www.data.go.kr")}
    if not o["tcp"]["apis.data.go.kr"].startswith("ok"):
        enc_out(o); return   # 막힌 서버 — 비교 못 함
    d1 = time.strftime("%Y%m%d", time.gmtime(time.time() - 2 * 86400))
    d7 = time.strftime("%Y%m%d", time.gmtime(time.time() - 8 * 86400))
    base = "https://apis.data.go.kr/1192000/VsslEtrynd5/Info5"
    one = {"prtAgCd": "020", "sde": d1, "ede": d1, "numOfRows": "1", "pageNo": "1"}
    seq = []
    def run(name, gap, n, params=one, headers=None, key_first=False, pages=False):
        for i in range(n):
            p = dict(params)
            if pages:
                p["pageNo"] = str(i + 1)
            r = call(base, p, headers, key_first=key_first)
            seq.append({"seq": name, "i": i, "st": r.get("st"), "s": r.get("s"), "err": (r.get("err") or "")[:90],
                        "code": (re.search(r"<resultCode>(\d+)</resultCode>", r.get("body") or "") or [None, None])[1],
                        "total": (re.search(r"<totalCount>(\d+)</totalCount>", r.get("body") or "") or [None, None])[1]})
            time.sleep(gap)
    run("close_fresh", 0, 1, headers={"Connection": "close"}); time.sleep(30)
    run("json_fresh", 0, 1, params={**one, "_type": "json"}); time.sleep(30)
    run("burst_0.2s", 0.2, 6); time.sleep(30)
    run("prod_keyfirst_7d_pages_0.2s", 0.2, 4, params={"prtAgCd": "020", "sde": d7, "ede": d1, "numOfRows": "50", "pageNo": "1"}, key_first=True, pages=True); time.sleep(30)
    run("prod_keyfirst_7d_pages_3s", 3, 4, params={"prtAgCd": "020", "sde": d7, "ede": d1, "numOfRows": "50", "pageNo": "1"}, key_first=True, pages=True); time.sleep(10)
    run("slow_5s", 5, 4)
    o["seq"] = seq
    enc_out(o)


if __name__ == "__main__":
    main()
