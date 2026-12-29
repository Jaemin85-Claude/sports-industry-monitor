# 임시 시험(병합 안 함 · PR 전에 지움): 168차 — v1.82 단톤·아크테릭스 읽는 길 실제 ERP 품번 시험 + 수기 후보 목록(메듀즈·더디엠·페이유에·멜리사)(암호화)(결과는 암호화)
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



import hashlib, urllib.request, datetime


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




def norm(c):
    return pf._sku_norm(c)


def run_brand(raw, erp_brand, b, only_q=None):
    rx = re.compile(pf.SKU_BRANDS[b]["rx"]); qf = pf.SKU_BRANDS[b]["q"]
    by = {}
    for it in raw:
        if not isinstance(it, dict) or str(it.get("brand") or "").strip().upper() != erp_brand:
            continue
        c = norm(it.get("code"))
        if not c:
            continue
        cc = c
        if b == "아크테릭스":
            cc = pf.SKU_BRANDS[b]["norm"](c)
            if only_q and cc != only_q:
                continue
            by.setdefault(cc, [])
            if cc not in by[cc]:
                by[cc].append(cc)
            continue
        if not rx.match(c):
            by.setdefault("__shape__", []).append(c); continue
        by.setdefault(qf(c), []).append(c)
    out = {"by": {k: v for k, v in by.items()}}
    idx = None
    if b == "단톤":
        t0 = time.time()
        idx = pf._sku_index(b, "KR", stop=time.time() + 300)
        out["idx"] = {"n": len(idx), "partial": bool(getattr(idx, "partial", False)), "nocode": list(getattr(idx, "nocode", []))[:5], "secs": int(time.time() - t0),
                      "alive_none": pf._sm_alive(b, idx, None)}
    res = {}
    for q, codes in by.items():
        if q == "__shape__":
            continue
        try:
            g, nf = pf._sku_fetch(b, "KR", q, codes, idx if idx is not None else {})
            res[q] = {"codes": codes, "nf": nf, "got": {k: (list(v) if isinstance(v, set) else [v[0], (v[1] or {}).get("lst"), (v[1] or {}).get("cur_price"), v[2], v[3], v[4], v[5]] if isinstance(v, tuple) else v) for k, v in g.items()}}
        except Exception as e:
            res[q] = {"codes": codes, "err": f"{type(e).__name__}: {str(e)[:200]}"}
    out["res"] = res
    return out


def cards(base, path, pages=6):
    items, seen = [], set()
    for pg in range(1, pages + 1):
        u = f"{base}{path}" + (("&" if "?" in path else "?") + f"page={pg}" if pg > 1 else "")
        try:
            r = pf.get(u)
        except Exception as e:
            items.append({"err": f"{u} {type(e).__name__}: {str(e)[:100]}"}); break
        ls = list(dict.fromkeys(re.findall(r'href="(/product/[^"?#]+?/(\d+)/)', r.text)))
        new = [x for x in ls if x[1] not in seen]
        if not new:
            break
        for l_, no in new:
            seen.add(no)
            i = r.text.find(l_)
            blk = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", r.text[i:i + 2500]))[:400]
            items.append({"u": l_, "no": no, "card": blk})
    return items


def cat_links(base):
    r = pf.get(base + "/")
    return list(dict.fromkeys(re.findall(r'href="(/(?:category/[^"]+?/\d+/|product/list\.html\?cate_no=\d+))"', r.text)))[:40]


def pagefull(base, l_):
    rr = pf.get(base + l_)
    t = rr.text
    o = {"u": l_, "name": pf._ld_name(t)}
    try:
        f = pf.cafe24_full(t)
        o["full"] = [f[0], {k: v for k, v in (f[1] or {}).items() if k in ("lst", "cur_price", "sale")}] if f else None
    except Exception as e:
        o["full_err"] = f"{type(e).__name__}: {str(e)[:100]}"
    o["meta"] = re.findall(r'product:(?:price|sale_price):amount"\s*content="([\d.]+)"', t)[:4]
    o["text"] = re.sub(r"\s+", " ", re.sub(r"<[^>]+>", " ", t[t.find("infoArea"):t.find("infoArea") + 6000] if "infoArea" in t else ""))[:700]
    return o


def main():
    t0 = time.time()
    raw = erp_list()
    if not isinstance(raw, list):
        enc_out({"err": "목록 못 받음"}); return
    out = {"n_raw": len(raw)}
    for nm, fn in (("danton", lambda: run_brand(raw, "DANTON", "단톤")), ("arc", lambda: run_brand(raw, "ARCTERYX", "아크테릭스", only_q="10065"))):
        try:
            out[nm] = fn()
        except Exception:
            out[nm] = {"err": traceback.format_exc()[-1500:]}
    out["erp"] = {b: [{"c": it.get("code"), "n": it.get("name")} for it in raw if isinstance(it, dict) and str(it.get("brand") or "").strip().upper() == b]
                  for b in ("MEDUSE", "DERDM", "FEIYUE", "MELISSA", "ARCTERYX")}
    out["erp"]["ARCTERYX"] = [x for x in out["erp"]["ARCTERYX"] if str(x["c"]).startswith(("6796", "10065"))]
    cat = {}
    for key, base, paths in (("meduse", "https://toebox.com", ["/category/meduse/737/", "/category/meduse/738/"]),
                             ("feiyue", "https://unitedlabels.co.kr", ["/category/feiyue/83/"]),
                             ("derdm", "https://derdm.com", None), ("melissa", "https://shopmelissa.kr", None)):
        try:
            ps = paths or cat_links(base)
            lst = []
            for p in ps[:14]:
                lst += [dict(x, cat=p) for x in cards(base, p)]
                if time.time() - t0 > 1000:
                    break
            seen, uniq = set(), []
            for x in lst:
                if x.get("no") and x["no"] in seen:
                    continue
                seen.add(x.get("no")); uniq.append(x)
            cat[key] = {"paths": ps[:14], "items": uniq}
            if key in ("meduse", "feiyue", "derdm"):
                cat[key]["pages"] = []
                for x in uniq[:45]:
                    if x.get("u") and time.time() - t0 < 1150:
                        try:
                            cat[key]["pages"].append(pagefull(base, x["u"]))
                        except Exception as e:
                            cat[key]["pages"].append({"u": x["u"], "err": f"{type(e).__name__}: {str(e)[:100]}"})
        except Exception as e:
            cat[key] = {"err": f"{type(e).__name__}: {str(e)[:200]}"}
    out["cat"] = cat
    out["secs"] = int(time.time() - t0)
    enc_out(out)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        enc_out({"err": traceback.format_exc()[-1500:]})
