# 임시 시험(병합 안 함 · PR 전에 지움): 75차 — 어그·호카·리바이스 국내에 없는 색상의 같은 모델 국내 정가(모델 단위 채우기 가능 수 · 결과는 암호화)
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
def tag(u):
    return "|".join(x[:120] for x in re.findall(r"<title[^>]*>([^<]{0,160})", u or "", re.I)[:1])


def bot_marks(t):
    return [k for k in ("Just a moment", "Client Challenge", "Access Denied", "captcha", "_fs-ch-", "cf-chl", "px-captcha", "Pardon Our Interruption") if k.lower() in (t or "").lower()]


def rob_lines(txt):
    out, keep = [], False
    for ln in (txt or "").splitlines():
        s = ln.split("#", 1)[0].strip()
        if not s:
            continue
        if s.lower().startswith("user-agent"):
            keep = s.split(":", 1)[1].strip() in ("*", pf.BOT, pf.OLD_BOT)
        if keep or s.lower().startswith("user-agent") or s.lower().startswith("sitemap"):
            out.append(s[:160])
    return out[:60]

def none_codes():
    """prices.json kr_none 꼬리표·kr_status none으로 '국내 공식 판매 없음'인 목록 품번(브랜드별)"""
    url, tok = os.environ.get(pf.SKU_ENV_URL, "").strip(), pf._sku_token()
    req = urllib.request.Request(url, headers={"Authorization": f"Bearer {tok}", "Accept": "application/json", "User-Agent": pf.UA})
    opener = urllib.request.build_opener(pf._NoRedirect)
    raw = None
    for w in (0, 15, 30):
        time.sleep(w)
        try:
            with opener.open(req, timeout=40) as r:
                raw = json.loads(r.read()).get("items"); break
        except Exception:
            pass
    P = json.load(open("docs/prices.json"))
    key = hashlib.pbkdf2_hmac("sha256", tok.encode(), b"kr-none|v1", pf.KR_NONE_ITER, 32)
    kn = P.get("kr_none") or {}
    d_, tags = kn.get("d") or "", set(kn.get("tags") or [])
    st = {(it.get("brand"), it.get("code")): it.get("kr_status") for it in P.get("items") or [] if it.get("kind") == "sku"}
    out = collections.defaultdict(set)
    for it in raw or []:
        if not isinstance(it, dict) or str(it.get("status") or "").lower() == "planned":
            continue
        b = pf._SKU_AL.get(pf._SKU_KEY(str(it.get("brand") or "")))
        c = pf._sku_norm(it.get("code"))
        if b not in ("어그", "호카", "리바이스") or not c:
            continue
        tg = hmac.new(key, f"{d_}|{c}".encode(), hashlib.sha256).hexdigest()[:16] in tags
        if tg or st.get((b, c)) == "none":
            out[b].add(c)
    return out


def main():
    t0 = time.time()
    pf._QUIET[0] = True
    N = none_codes()
    o = {"n_none": {b: len(v) for b, v in N.items()}}
    for b in ("어그", "호카"):
        h0 = dict(pf.SKU_BRANDS[b])
        res = {}
        for m_ in sorted({c.split("-")[0] for c in N.get(b, ())}):
            if time.time() > T_END - 120:
                res[m_] = "time"; continue
            pf.SKU_BRANDS[b] = dict(h0, model=True)
            try:
                g, n = pf._kr_retail(b, m_, [m_])
                res[m_] = {k: (sorted(v) if isinstance(v, set) else [v[0], (v[1] or {}).get("cur_price"), (v[2] or "")[:40], v[5] if len(v) > 5 else None]) for k, v in g.items()}
            except Exception as e:
                res[m_] = f"{type(e).__name__}: {str(e)[:120]}"
            finally:
                pf.SKU_BRANDS[b] = h0
        o[b] = {"codes_per_model": collections.Counter(c.split("-")[0] for c in N.get(b, ())).most_common(), "res": res}
    # 리바이스 — 국내 공식몰 목록(스타일 단위 값)
    try:
        b = "리바이스"
        ix = pf._sku_index(b, "KR", None, time.time() + 200)
        h0 = dict(pf.SKU_BRANDS[b])
        res = {}
        for c in sorted(N.get(b, ())):
            q = pf._seg1(c)
            ents = ix.get(q) or []
            if not ents:
                res[c] = "style absent"; continue
            vs = [x for e in ents for x in e["vs"] if pf._seg1(x[0]) == q]
            prices = sorted({round(max(x[1] or 0, x[2] or 0)) for x in vs})[:12]
            pf.SKU_BRANDS[b] = dict(h0, model=True)
            try:
                g, n = pf._shop_kr_pick(b, q, [c], ents, ix)
                res[c] = {"n_vs": len(vs), "prices": prices, "got": {k: (sorted(v) if isinstance(v, set) else [v[0], v[5] if len(v) > 5 else None]) for k, v in g.items()}}
            except Exception as e:
                res[c] = {"n_vs": len(vs), "prices": prices, "err": f"{type(e).__name__}: {str(e)[:120]}"}
            finally:
                pf.SKU_BRANDS[b] = h0
        o[b] = {"partial": ix.partial, "res": res}
    except Exception:
        o["levis_err"] = traceback.format_exc()[-800:]
    o["secs"] = int(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
