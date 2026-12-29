# 임시 시험(병합 안 함 · PR 전에 지움): 180차 — 톰브라운 한국 몰 읽기(v1.83 고친 코드 · 검토 반영) 확인 + 대표 상품 품번 색인 확인(결과는 암호화)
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
import hashlib, urllib.request, datetime, requests


def erp_list():
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    if not url or not tok:
        return None
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                return json.loads(r.read()).get("items")
        except Exception:
            pass
    return None


def prices():
    u = f"https://raw.githubusercontent.com/{os.environ.get('GITHUB_REPOSITORY')}/main/docs/prices.json"
    with urllib.request.urlopen(urllib.request.Request(u, headers={"User-Agent": pf.UA}), timeout=60) as r:
        return json.loads(r.read())




def main():
    t0 = time.time()
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    b = "톰브라운"
    codes = [pf._sku_norm(str(it.get("code") or "")) for it in raw if isinstance(it, dict) and pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or ""))) == b]
    o = {"codes": codes}
    idx = pf._sku_index(b, "KR", stop=time.time() + 300)
    o["idx"] = {"n": len(idx), "partial": bool(getattr(idx, "partial", False)), "cut": bool(getattr(idx, "cut", False)), "nosku_n": len(getattr(idx, "nosku", []) or []),
                "nosku_ex": (getattr(idx, "nosku", []) or [])[:15], "secs": int(time.time() - t0)}
    # 품번 꼴이 안 맞는 변형 예(덜 끝난 색인 까닭)
    res = {}
    h = pf.SKU_BRANDS[b]
    for c in codes:
        if not re.match(h["rx"], c):
            res[c] = "shape"; continue
        try:
            g, nf = pf._sku_fetch(b, "KR", h["q"](c), [c], idx)
            res[c] = {"nf": nf, "got": {k: (sorted(v) if isinstance(v, set) else [v[0], v[1], v[2], v[4], v[5]] if isinstance(v, tuple) else str(v)) for k, v in g.items()}}
        except Exception as e:
            res[c] = f"{type(e).__name__}: {str(e)[:200]}"
    o["res"] = res
    reps = [x for x in pf.PRODUCTS if x.get("brand") == b]
    o["rep_in_idx"] = sum(1 for x in reps if pf._sm_find(b, idx, pf._tb_key(x["code"])))
    o["rep_n"] = len(reps)
    o["alive"] = pf._sm_alive(b, idx, [pf._tb_key(x["code"]) for x in reps])
    import collections as _c
    o["round_bad"] = sum(1 for k, es in idx.items() for e in es for x in e["vs"] if x[1] and round(max(x[1] or 0, x[2] or 0)) % 1000)
    o["vs_n"] = sum(len(e["vs"]) for es in idx.values() for e in es)
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
