# 임시 시험(병합 안 함 · PR 전에 지움): 142차 — 수기 입력 후보 3차 보충: 컬리 사이트맵 구조·상품 페이지 자료 · 랩·피엘라벤 한국몰 주소 꼴(결과는 암호화 · 대표 결정 12/27)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음
import os, re, time, urllib.parse, collections
from html import unescape
import probe141 as P


def kurlysm(stop):
    o = {}
    t = P.kget("https://www.kurly.com/sitemap/index-sitemap.xml").text
    locs = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", t)
    o["index_n"], o["index"] = len(locs), locs[:80]
    o["children"] = []
    for s in locs[:40]:
        if time.time() > stop:
            break
        try:
            tt = P.kget(unescape(s)).text
        except Exception as e:
            o["children"].append({"s": s, "err": str(e)[:120]}); continue
        cl = re.findall(r"<loc>\s*([^<]+?)\s*</loc>", tt)
        o["children"].append({"s": s, "n": len(cl), "kb": len(tt) // 1000, "sample": cl[:4],
                              "img_title": re.findall(r"<image:(?:title|caption)>([^<]{1,120})</image", tt)[:5],
                              "has_sr": len(re.findall(r"스포티앤리치|SPORTY", tt)), "head": tt[:300]})
    for g in ("1002123112", "1002076553"):
        try:
            r = P.kget(f"https://www.kurly.com/goods/{g}")
            kp = P.kurly_page(r.text, f"https://www.kurly.com/goods/{g}")
            o.setdefault("goods", []).append({k: kp.get(k) for k in ("title", "nd_len", "k_prices", "k_names", "k_seller", "k_goods", "ld", "meta")})
        except Exception as e:
            o.setdefault("goods", []).append({"g": g, "err": str(e)[:160]})
    return o


def links(base, path="/"):
    t = P.kget(base + path).text
    hrefs = [unescape(x) for x in re.findall(r'href="([^"#]+)"', t)]
    pats = collections.Counter(re.sub(r"\d+", "N", urllib.parse.urlsplit(h).path)[:60] for h in hrefs)
    return {"n": len(hrefs), "pats": pats.most_common(60), "sample": hrefs[:120], "next": len(re.findall("__NEXT_DATA__", t)),
            "nuxt": len(re.findall("__NUXT__", t)), "kb": len(t) // 1000}


def main():
    stop = P.T0 + P.BUDGET - 60
    task = os.environ.get("PROBE_TASK")
    o = {"task": task}
    if task == "kurlysm":
        o.update(kurlysm(stop))
    elif task == "rabfj":
        for k, b in (("rab", "https://rab.equipment"), ("fj", "https://www.fjallraven.co.kr")):
            try:
                o[k] = links(b, "/kr" if k == "rab" else "/")
                o[k + "_robots"] = P.kget(b + "/robots.txt").text[:2500]
            except Exception as e:
                o[k + "_err"] = str(e)[:200]
    o["secs"] = int(time.time() - P.T0)
    P.enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        P.enc_out({"err": traceback.format_exc()[-1500:]})
