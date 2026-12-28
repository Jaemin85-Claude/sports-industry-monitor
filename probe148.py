# 임시 시험(병합 안 함 · PR 전에 지움): 148차 — 해양수산부 선박입출항 오픈 API(PORT-MIS 15006353) 연결 끊김 원인 확인 — 서버 4대 · 요청 방식·주소 바꿔 보기(인증키는 가림 · 결과는 암호화)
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


def call(url, params, headers=None, timeout=25):
    p = dict(params); p["serviceKey"] = KEY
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
    tests = [("customs_control", "https://apis.data.go.kr/1220000/cntyperetprgtqtyacrs/getCntyPerEtprGtqtyAcrs", {"strtYymm": "202611", "endYymm": "202611", "numOfRows": "1", "pageNo": "1"}, None),
             ("pm_1day_1row", base, one, None),
             ("pm_7day_50", base, {"prtAgCd": "020", "sde": d7, "ede": d1, "numOfRows": "50", "pageNo": "1"}, None),
             ("pm_conn_close", base, one, {"Connection": "close"}),
             ("pm_json", base, {**one, "_type": "json"}, None),
             ("pm_http", base.replace("https://", "http://"), one, None),
             ("pm_port030", base, {**one, "prtAgCd": "030"}, None),
             ("pm_noparams", base, {}, None),
             ("pm_wrong_op", "https://apis.data.go.kr/1192000/VsslEtrynd5/InfoX", one, None),
             ("pm_other_mof", "https://apis.data.go.kr/1192000/CtnrOtrtrnInfo/Info", one, None)]
    o["tests"] = []
    for name, u, p, h in tests:
        o["tests"].append({"name": name, **call(u, p, h)})
        time.sleep(2)
    if o["tcp"]["www.data.go.kr"].startswith("ok"):
        try:
            rp = urllib.robotparser.RobotFileParser()
            rp.parse(requests.get("https://www.data.go.kr/robots.txt", headers=UA, timeout=20).text.splitlines())
            pg = "https://www.data.go.kr/data/15006353/openapi.do"
            if rp.can_fetch(UA["User-Agent"], pg):
                t = requests.get(pg, headers=UA, timeout=30).text
                vt = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)))
                o["page"] = {"kb": len(t) // 1000, "apis": list(dict.fromkeys(re.findall(r"https?://apis\.data\.go\.kr/1192000/[A-Za-z0-9_/]+", t)))[:20],
                             "dates": re.findall(r"(?:수정일|등록일|변경|갱신|이력)[^0-9]{0,24}(\d{4}-\d{2}-\d{2})", vt)[:12],
                             "notice": [vt[max(0, m.start() - 150): m.end() + 220] for m in re.finditer(r"폐기|종료|중단|이관|점검|장애|변경|신규|버전", vt)][:10]}
            else:
                o["page"] = "robots.txt가 막음"
        except Exception as e:
            o["page_err"] = M(f"{type(e).__name__}: {str(e)[:160]}")
    enc_out(o)


if __name__ == "__main__":
    main()
