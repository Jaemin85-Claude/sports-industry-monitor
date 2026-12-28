# 임시 시험(병합 안 함 · PR 전에 지움): 144차 — 랩 한국몰 분류 화면 구조(상품 주소 꼴·화면 자료) 확인(결과는 암호화)
# 우리 봇 이름(price_fetch get) · robots.txt 준수 · 봇 확인 화면이면 멈춤(우회 없음)
import os, re, time, urllib.parse, collections
from html import unescape
import probe141 as P


def main():
    o = {"task": "rabcat", "pages": []}
    for path in ("/kr/mens/all-jackets", "/kr/accessories-equipment/headwear", "/kr/mens/insulated-jackets"):
        try:
            t = P.kget("https://rab.equipment" + path).text
        except Exception as e:
            o["pages"].append({"p": path, "err": str(e)[:160]}); continue
        hrefs = [unescape(x) for x in re.findall(r'href="([^"#]+)"', t)]
        pats = collections.Counter(re.sub(r"\d+", "N", urllib.parse.urlsplit(h).path)[:70] for h in hrefs)
        o["pages"].append({"p": path, "kb": len(t) // 1000, "pats": pats.most_common(80),
                           "codes": list(dict.fromkeys(re.findall(r"\bQ[A-Z]{2}-\d{2,3}\b", t)))[:40],
                           "classes": collections.Counter(re.findall(r'class="([a-z-]*product[a-z-]*)', t)).most_common(20),
                           "scripts": collections.Counter(re.findall(r'type="(text/x-magento-init|application/ld\+json|application/json)"', t)).most_common(5),
                           "ld": [x[:600] for x in re.findall(r'(?s)<script type="application/ld\+json">(.*?)</script>', t)][:3],
                           "snip": [t[m.start() - 300: m.start() + 300] for m in list(re.finditer(r"QIP-25|QAB-39|QDB-12", t))[:3]]})
    o["secs"] = int(time.time() - P.T0)
    P.enc_out(o)


if __name__ == "__main__":
    try:
        main()
    except Exception:
        import traceback
        P.enc_out({"err": traceback.format_exc()[-1500:]})
