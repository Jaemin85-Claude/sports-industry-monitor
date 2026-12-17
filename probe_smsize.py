# 임시 시험(PR 전에 지움) — 국내 공식몰 사이트맵 색인(공개 자료만) · 4차: 메종키츠네 품번 없는 상품 수 · 받아 둔 국내 값 품번이 오늘 색인에 있는 비율
import time, datetime, json
import price_fetch as pf
pf._SKU_DAY[0] = datetime.date.today()
d = json.load(open("docs/prices.json"))
for b in ("가니", "메종키츠네", "캠퍼", "젠틀몬스터", "온러닝"):
    try:
        ix = pf._sku_index(b, "KR", None, time.time() + 170)
    except Exception as e:
        print(f"{b}: 오류 {type(e).__name__}"); continue
    qf = pf.SKU_BRANDS[b]["q"]
    xs = [it for it in d["items"] if it.get("brand") == b and ((it.get("m") or {}).get("KR") or {}).get("p") and not it["m"]["KR"].get("stale_since")]
    xs.sort(key=lambda it: str(it["m"]["KR"].get("obs_date") or it["m"]["KR"].get("seen") or ""), reverse=True)
    sku = [it for it in xs if it.get("kind") == "sku"]; rep = [it for it in xs if it.get("kind") != "sku"]
    def rate(L):
        h = sum(1 for it in L if pf._sm_find(b, ix, qf(str(it["code"]))))
        return f"{h}/{len(L)}"
    extra = ""
    if hasattr(ix, "ents"):
        blank = [e for e in ix.ents if e[2]]
        extra = f" · 품번 없는 상품 {len(blank)}/{len(ix.ents)}"
    print(f"{b}: 열쇠 {len(ix)}{extra} · SKU 국내 값 최근 10개 중 색인에 있음 {rate(sku[:10])} · 전체 {rate(sku)} · 대표 상품 {rate(rep)}")
