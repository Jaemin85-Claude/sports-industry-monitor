# 임시 시험(병합 안 함 · PR 전에 지움): 61차 — 아크테릭스 한국 공식몰 상품 페이지(검색으로 찾은 후보) 정가 읽기 확인(결과는 암호화)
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


from html import unescape
import hashlib, hmac, urllib.request
H = lambda b: hashlib.sha256(b.encode()).hexdigest()[:16]
KEY = lambda s: re.sub(r"[^0-9A-Z]", "", str(s or "").upper())
D = lambda s: base64.b64decode(s).decode()
T_END = time.time() + 22 * 60


def T(u):
    try:
        r = pf.get(u)
        return r.text, str(r.url), r.status_code
    except Exception as e:
        return None, f"{type(e).__name__}: {str(e)[:200]}", None


def sn(t, rx, n=6, w=260, back=80):
    return [re.sub(r"\s+", " ", t[max(0, m.start() - back): m.start() + w]) for m in list(re.finditer(rx, t or "", re.I))[:n]]


def gap(host):
    pf.HOST_GAP[host] = max(pf.HOST_GAP.get(host, 0), pf.KR_GAP)


def erp_unc():
    """ERP 판매 중 품번 중 prices.json으로 아직 안 맞춰진 것 — 브랜드 해시별(모든 품번)"""
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    raw = None
    for w in (0, 15, 30, 60):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                raw = json.loads(r.read()).get("items"); break
        except Exception:
            pass
    if not isinstance(raw, list):
        return None
    P = json.load(open("docs/prices.json"))
    sku_c, sku_m, rep = set(), set(), collections.defaultdict(list)
    for it in P.get("items") or []:
        kr = ((it.get("m") or {}).get("KR") or {})
        b, c = it.get("brand"), pf._sku_norm(it.get("code"))
        if kr.get("p"):
            if it.get("kind") == "sku":
                sku_c.add((b, c))
                if kr.get("lvl") == "model":
                    sku_m.add((b, c))
            else:
                rep[b].append(c)
    out = collections.defaultdict(list)
    for it in raw:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        rb = str(it.get("brand") or "?").strip()
        b = pf._SKU_AL.get(pf._SKU_KEY(rb)) or rb.upper()
        c = pf._sku_norm(it.get("code"))
        if not c or (b, c) in sku_c or (b, re.split(r"[-.]", c)[0]) in sku_m or any(r and c.startswith(r) for r in rep.get(b, ())):
            continue
        out[H(b)].append(c)
    return out


CAND = [686721, 686705, 686942, 686932, 685957, 684987, 685286, 685300]


def main():
    U = erp_unc() or {}
    unc = sorted({pf._arc_norm(c) for c in U.get(H("아크테릭스"), [])})
    gap("arcteryx.co.kr")
    o = {"unc": unc, "pages": {}}
    ok, why = pf.robots_ok(pf.ARC_KR_VIEW.format(1))[:2]
    o["robots"] = [ok, str(why)[:80]]
    found = {}
    for vid in CAND:
        u = pf.ARC_KR_VIEW.format(vid)
        t, fu, st = T(u)
        if not t:
            o["pages"][vid] = {"err": fu}; continue
        ks = sorted({str(n.get("sku") or "").upper() for n in pf._ld_nodes(t) if pf._types(n) & {"product", "productgroup"}})
        r_ = {"st": st, "final": str(fu)[-60:], "skus": ks[:4], "season": pf._arc_season(t), "name": pf._ld_name(t)}
        for k in ks:
            mm = re.match(r"^[A-Z]{4,6}0*(\d+)$", k)
            if not mm:
                continue
            mdl = str(int(mm.group(1)))
            try:
                full, ex = pf.page_price(t, k, "KRW", [k.lower()])
                r_.setdefault("read", []).append([k, mdl, full, bool(ex.get("lst")), ex.get("sp"), ex.get("by")])
                if ex.get("lst"):
                    found.setdefault(mdl, []).append([vid, full, pf._arc_season(t)])
            except Exception as e:
                r_.setdefault("read", []).append([k, mdl, f"{type(e).__name__}: {str(e)[:120]}"])
        o["pages"][vid] = r_
    o["found_models"] = sorted(found)
    o["hits"] = {c: found.get(c, []) for c in unc}
    enc_out(o)


if __name__ == "__main__":
    main()
