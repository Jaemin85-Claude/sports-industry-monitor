# 임시 시험(병합 안 함 · PR 전에 지움): 143차 — 수기 입력 후보 3차 보충: 랩 한국몰·피엘라벤 코리아 분류 목록 → 상품 페이지(결과는 암호화 · 대표 결정 12/27)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음) · 결과는 암호화해서만 찍음
import os, re, time, urllib.parse
from html import unescape
import probe141 as P


def fa(rx, t):
    return [y if isinstance(y, str) else next((g for g in y if g), "") for y in re.findall(rx, t)]


def collect(base, home, cat_rx, prod_rx, page_fmt, stop, max_cat=60, max_pg=15):
    st = {"cats": 0, "pages": 0, "err": []}
    t = P.kget(base + home).text
    cats = list(dict.fromkeys(urllib.parse.urljoin(base, unescape(x)).split("#")[0] for x in fa(cat_rx, t)))
    prods = list(dict.fromkeys(urllib.parse.urljoin(base, unescape(x)).split("#")[0] for x in fa(prod_rx, t) if x))
    st["cat_urls"] = len(cats)
    for c in cats[:max_cat]:
        if time.time() > stop - 900:
            st["cut"] = True; break
        st["cats"] += 1
        for pg in range(1, max_pg + 1):
            u = c if pg == 1 else c + ("&" if "?" in c else "?") + page_fmt.format(pg)
            try:
                tt = P.kget(u).text
            except Exception as e:
                st["err"].append(f"{u[-60:]}: {type(e).__name__}: {str(e)[:80]}"); break
            st["pages"] += 1
            new = [x for x in dict.fromkeys(urllib.parse.urljoin(base, unescape(y)).split("#")[0] for y in fa(prod_rx, tt) if y) if x not in prods]
            prods += new
            if not new:
                break
    st["n_prod"] = len(prods)
    items, err, cut = P.read_pages(prods, 600, stop)
    st.update({"read": len(items), "rerr": err, "rcut": cut})
    return items, st


def main():
    stop = P.T0 + P.BUDGET - 60
    task = os.environ.get("PROBE_TASK")
    o = {"task": task}
    if task == "rab":
        items, st = collect("https://rab.equipment", "/kr",
                            r'href="((?:https://rab\.equipment)?/kr/(?:mens|womens|accessories-equipment|backpacks|new-arrivals|expedition-collection|sale)[^"?#]*)"',
                            r'<a[^>]+class="[^"]*product-item-link[^"]*"[^>]+href="([^"]+)"|<a[^>]+href="([^"]+)"[^>]+class="[^"]*product-item-link',
                            "p={}", stop)
        o.update({"items": items, "st": st})
    elif task == "fj":
        items, st = collect("https://www.fjallraven.co.kr", "/", r'href="([^"]*/app/category/lists/\d+[^"#]*)"', r'href="([^"]*/app/product/detail/\d+/\d+[^"#]*)"', "page={}", stop)
        o.update({"items": items, "st": st})
    o["secs"] = int(time.time() - P.T0)
    P.enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        P.enc_out({"err": traceback.format_exc()[-1500:]})
