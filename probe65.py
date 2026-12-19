# 임시 시험(병합 안 함 · PR 전에 지움): 65차 — MLB 국내 공식몰 사이트맵(결과는 암호화)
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


def main():
    U = erp_unc() or {}
    cs = sorted(set(U.get("46a4c6b519324e36", [])))
    base = D("aHR0cHM6Ly93d3cubWxiLWtvcmVhLmNvbQ=="); host = urllib.parse.urlsplit(base).netloc; gap(host)
    o = {"n": len(cs)}
    maps, urls, q, seen, t0 = [], [], [base + "/sitemap/index.xml"], set(), time.time()
    while q and len(maps) < 40 and time.time() - t0 < 600:
        u = q.pop(0)
        if u in seen:
            continue
        seen.add(u)
        try:
            r = pf.get(u)
        except Exception as e:
            maps.append([u[-60:], f"ERR {type(e).__name__}: {str(e)[:80]}"]); continue
        c = r.content
        import gzip as _gz
        txt = (_gz.decompress(c) if c[:2] == b"\x1f\x8b" else c).decode("utf-8", "replace")
        locs = [unescape(x) for x in re.findall(r"<loc>\s*([^<\s]+)\s*</loc>", txt)]
        idx = "<sitemapindex" in txt[:3000]
        maps.append([u[-60:], r.status_code, len(c), len(locs), idx, "</urlset>" in txt[-2000:] or "</sitemapindex>" in txt[-2000:],
                     re.findall(r"<lastmod>\s*([^<]+)</lastmod>", txt)[:1]])
        if idx:
            q += locs
        else:
            urls += locs
    o["maps"], o["n_urls"] = maps, len(urls)
    o["pat"] = collections.Counter(re.sub(r"[0-9A-Z]{5,}", "X", re.sub(r"^https?://[^/]+", "", u))[:40] for u in urls).most_common(8)
    pd = {}
    for u in urls:
        m = re.search(r"/product-detail/([^/?#]+)", u)
        if m:
            pd[urllib.parse.unquote(m.group(1)).upper()] = 1
    o["n_pd"] = len(pd)
    o["pd_shapes"] = collections.Counter(re.sub(r"[A-Z]", "A", re.sub(r"\d", "9", k)) for k in pd).most_common(6)
    o["erp_in_sm"] = {c: (c.upper() in pd) for c in cs}
    o["styles_in_sm"] = {c: any(k.startswith(c.upper().split("-")[0]) for k in pd) for c in cs}
    o["pub_in_sm"] = {k: (k in pd) for k in ("3ACP1201N-50NYS", "3ACP7701N-50WHS")}
    o["secs"] = round(time.time() - t0)
    enc_out(o)


if __name__ == "__main__":
    main()
