# 임시 시험(병합 안 함 · PR 전에 지움): 184차 — v1.84 단톤 새 규칙으로 실제 목록 읽기(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음(ERP 품번·브랜드 구성이 공개 로그에 남지 않게)
import base64, collections, json, os, re, subprocess, sys, tempfile, time, traceback, urllib.parse, zlib
import price_fetch as pf

PUB = open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "probe_kr13.pub")).read()
TASK = os.environ.get("PROBE_TASK", "all")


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




import hashlib, hmac, urllib.request, datetime
from html import unescape
NK = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
_LAST = {}


def kget(u):
    h = urllib.parse.urlsplit(u).netloc
    w = 3.0 - (time.time() - _LAST.get(h, 0))
    if w > 0:
        time.sleep(w)
    _LAST[h] = time.time()
    return pf.get(u)


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None, None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items"), tok
        except Exception:
            pass
    return None, tok




def dt_task(raw):
    codes = sorted({str(it.get("code") or "").strip().upper() for it in raw if isinstance(it, dict) and NK(it.get("brand")) == "DANTON"})
    h = pf.SKU_BRANDS["단톤"]
    idx = pf._dt_index()
    o = {"n_codes": len(codes), "n_styles": len(idx), "partial": bool(getattr(idx, "partial", False)), "bags": bool(getattr(idx, "bags", False))}
    by = {}
    for c in codes:
        if re.match(h["rx"], c):
            by.setdefault(h["q"](c), []).append(c)
    res = {}
    pf._DT_KNOWN.clear()
    for q, cs in by.items():
        ents = idx.get(q)
        if not ents:
            res[q] = {"codes": cs, "in_idx": False}
            continue
        got, _ = pf._dt_pick(q, cs, ents)
        res[q] = {"codes": cs, "in_idx": True, "n_ents": len(ents), "sale": [e["sale"] for e in ents],
                  "got": {k: (sorted(v) if isinstance(v, set) else [v[0], (v[1] or {}).get("cur_price"), (v[1] or {}).get("lst"), v[2]]) for k, v in got.items()}}
    o["res"] = res
    return o


def main():
    t0 = time.time()
    raw, tok = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    o = {"today": str(datetime.date.today())}
    try:
        o["dt"] = dt_task(raw)
    except Exception:
        o["dt"] = {"err": traceback.format_exc()[-1500:]}
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
