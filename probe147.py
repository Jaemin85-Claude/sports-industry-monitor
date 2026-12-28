# 임시 시험(병합 안 함 · PR 전에 지움): 147차 — 해양수산부 선박입출항 오픈 API(PORT-MIS 15006353) 연결 끊김 원인 확인(인증키는 가림 · 결과는 암호화)
import base64, json, os, re, subprocess, tempfile, time, urllib.parse, urllib.robotparser, zlib
import requests

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
KEY = os.environ.get("DATA_GO_KR_API_KEY", "").strip()
UA = {"User-Agent": "Mozilla/5.0 (market-monitor logistics)"}
M = lambda s: str(s).replace(KEY, "***").replace(urllib.parse.quote(KEY, safe=""), "***") if KEY else str(s)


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


def call(url, params, timeout=40):
    p = dict(params); p["serviceKey"] = KEY
    t0 = time.time()
    try:
        r = requests.get(url, params=p, headers=UA, timeout=timeout)
        return {"st": r.status_code, "s": round(time.time() - t0, 1), "h": {k: v for k, v in r.headers.items() if k.lower() in ("content-type", "server", "content-length")},
                "body": M(r.text[:600])}
    except Exception as e:
        return {"err": M(f"{type(e).__name__}: {str(e)[:220]}"), "s": round(time.time() - t0, 1)}


def main():
    o = {"key_len": len(KEY)}
    d1 = time.strftime("%Y%m%d", time.gmtime(time.time() - 2 * 86400))
    d7 = time.strftime("%Y%m%d", time.gmtime(time.time() - 8 * 86400))
    base = "https://apis.data.go.kr/1192000/VsslEtrynd5/Info5"
    tests = [("pm_1day_1row", base, {"prtAgCd": "020", "sde": d1, "ede": d1, "numOfRows": "1", "pageNo": "1"}),
             ("pm_7day_50", base, {"prtAgCd": "020", "sde": d7, "ede": d1, "numOfRows": "50", "pageNo": "1"}),
             ("pm_http_1day", base.replace("https://", "http://"), {"prtAgCd": "020", "sde": d1, "ede": d1, "numOfRows": "1", "pageNo": "1"}),
             ("pm_other_port_1day", base, {"prtAgCd": "030", "sde": d1, "ede": d1, "numOfRows": "1", "pageNo": "1"}),
             ("pm_noparams", base, {}),
             ("customs_control", "https://apis.data.go.kr/1220000/natImexpTrendList/getNatImexpTrendList", {"numOfRows": "1", "pageNo": "1"})]
    o["tests"] = []
    for name, u, p in tests:
        o["tests"].append({"name": name, "url": M(u), **call(u, p)})
        time.sleep(2)
    # 데이터셋 화면(우리 봇 · robots.txt 확인) — 요청 주소·변경 안내
    rp = urllib.robotparser.RobotFileParser()
    try:
        rp.parse(requests.get("https://www.data.go.kr/robots.txt", headers=UA, timeout=20).text.splitlines())
        for pg in ("https://www.data.go.kr/data/15006353/openapi.do",):
            if not rp.can_fetch(UA["User-Agent"], pg):
                o.setdefault("pages", []).append({"u": pg, "robots": "막음"}); continue
            t = requests.get(pg, headers=UA, timeout=30).text
            vt = re.sub(r"\s+", " ", re.sub(r"(?s)<[^>]+>", " ", re.sub(r"(?is)<(script|style)[^>]*>.*?</\1>", " ", t)))
            o.setdefault("pages", []).append({"u": pg, "kb": len(t) // 1000,
                                              "apis": list(dict.fromkeys(re.findall(r"https?://apis\.data\.go\.kr/1192000/[A-Za-z0-9_/]+", t)))[:20],
                                              "ops": list(dict.fromkeys(re.findall(r"/(VsslEtrynd\w*/\w+)", t)))[:20],
                                              "dates": re.findall(r"(?:수정일|등록일|변경|갱신)[^0-9]{0,20}(\d{4}-\d{2}-\d{2})", vt)[:12],
                                              "notice": [vt[max(0, m.start() - 120): m.end() + 200] for m in re.finditer(r"폐기|종료|중단|이관|변경 안내|신규", vt)][:6]})
    except Exception as e:
        o["page_err"] = M(f"{type(e).__name__}: {str(e)[:160]}")
    enc_out(o)


if __name__ == "__main__":
    main()
