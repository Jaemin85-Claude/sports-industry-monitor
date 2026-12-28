# 임시 시험 151차 — PortWatch(ArcGIS) 429 원인 확인 · 공개 API(키 없음) · 저장 안 함 · 병합 안 함
import json, os, time, socket, requests
UA = {"User-Agent": "Mozilla/5.0 (market-monitor logistics)"}
BASE = "https://services9.arcgis.com/weJ1QsnbMYJlCHdG/arcgis/rest/services"
TASK = os.environ.get("PROBE_TASK", "?")
def ip():
    try:
        return requests.get("https://ipinfo.io/json", timeout=8).json().get("ip", "?").rsplit(".", 2)[0] + ".x.x"
    except Exception as e:
        return "?"
HDR = ("retry-after", "x-esri-ratelimit-limit", "x-esri-ratelimit-remaining", "x-esri-ratelimit-reset", "x-esri-query-request-units",
       "x-esri-org-request-units-per-min", "x-esri-ftiles-cache-compress", "x-cache", "via", "server", "x-amz-cf-pop", "age", "cache-control", "date")
def call(name, url, params=None):
    t = time.monotonic()
    try:
        r = requests.get(url, params=params, headers=UA, timeout=(15, 60))
        s = round(time.monotonic() - t, 1)
        h = {k: v for k, v in r.headers.items() if k.lower() in HDR or k.lower().startswith("x-esri") or "rate" in k.lower()}
        body = r.text
        try:
            d = r.json()
        except ValueError:
            d = None
        err = d.get("error") if isinstance(d, dict) else None
        summ = {}
        if isinstance(d, dict) and not err:
            for k in ("count", "currentVersion", "name", "maxRecordCount", "serviceItemId"):
                if k in d:
                    summ[k] = d[k]
            if "features" in d:
                summ["features"] = len(d["features"])
                if d["features"]:
                    summ["first"] = d["features"][0].get("attributes")
            ei = d.get("editingInfo")
            if ei:
                summ["editingInfo"] = ei
            if "services" in d:
                summ["services"] = [x.get("name") for x in d["services"]]
        print(json.dumps({"task": TASK, "name": name, "st": r.status_code, "s": s, "err": err, "summ": summ, "hdr": h,
                          "body0": body[:300] if err or r.status_code != 200 else ""}, ensure_ascii=False), flush=True)
        return r.status_code, err
    except Exception as e:
        print(json.dumps({"task": TASK, "name": name, "exc": f"{type(e).__name__}: {str(e)[:200]}", "s": round(time.monotonic() - t, 1)}), flush=True)
        return None, None
print(json.dumps({"task": TASK, "ip": ip()}), flush=True)
steps = [
    ("services_list", f"{BASE}?f=json", None),
    ("choke_layer_info", f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0", {"f": "json"}),
    ("ports_layer_info", f"{BASE}/Daily_Ports_Data/FeatureServer/0", {"f": "json"}),
    ("choke_count_1eq1", f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0/query", {"where": "1=1", "returnCountOnly": "true", "f": "json"}),
    ("choke_count_pid", f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0/query", {"where": "portid='chokepoint6'", "returnCountOnly": "true", "f": "json"}),
    ("choke_1row", f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0/query", {"where": "portid='chokepoint6'", "outFields": "date,n_total", "orderByFields": "date DESC", "resultRecordCount": 1, "f": "json"}),
    ("choke_prod", f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0/query", {"where": "portid='chokepoint6' AND year>=2025", "outFields": "n_total,n_container", "orderByFields": "date ASC", "resultOffset": 0, "resultRecordCount": 1000, "f": "json"}),
    ("ports_count_pid", f"{BASE}/Daily_Ports_Data/FeatureServer/0/query", {"where": "portid='port744'", "returnCountOnly": "true", "f": "json"}),
    ("ports_1row", f"{BASE}/Daily_Ports_Data/FeatureServer/0/query", {"where": "portid='port744'", "outFields": "date,portcalls", "orderByFields": "date DESC", "resultRecordCount": 1, "f": "json"}),
    ("ports_prod", f"{BASE}/Daily_Ports_Data/FeatureServer/0/query", {"where": "portid='port744' AND year>=2025", "outFields": "portcalls,portcalls_container", "orderByFields": "date ASC", "resultOffset": 0, "resultRecordCount": 1000, "f": "json"}),
    ("choke_geojson_1row", f"{BASE}/Daily_Chokepoints_Data/FeatureServer/0/query", {"where": "portid='chokepoint6'", "outFields": "date", "resultRecordCount": 1, "f": "geojson"}),
    ("portwatch_site", "https://portwatch.imf.org/", None),
]
for name, url, params in steps:
    call(name, url, params)
    time.sleep(3)
