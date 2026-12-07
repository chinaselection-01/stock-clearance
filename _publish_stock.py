#!/usr/bin/env python3
# Publish 49 stock listings (KC001-KC049) to Supabase.
# price=0 => 前端显示"询价/Inquiry"（已改 money()）
import json, re, urllib.request, urllib.parse, time

URL = "https://qraplgjkmtyhxymgtpvw.supabase.co"
ANON = "sb_publishable_rrYZ48rGgNaXmEnOLD0Y2g_LCAUjFBZ"

def req(method, path, body=None, token=None, params=None, ignore=False):
    url = URL + path
    if params:
        url += "?" + urllib.parse.urlencode(params)
    data = json.dumps(body).encode() if body is not None else None
    rq = urllib.request.Request(url, data=data, method=method)
    rq.add_header("apikey", ANON)
    rq.add_header("Content-Type", "application/json")
    if token:
        rq.add_header("Authorization", "Bearer " + token)
    if ignore:
        rq.add_header("Prefer", "resolution=ignore")
    return urllib.request.urlopen(rq, timeout=30)

def signup():
    r = req("POST", "/auth/v1/signup", {"is_anonymous": True})
    j = json.loads(r.read().decode())
    return j["access_token"], j["user"]["id"]

token, uid = signup()
print("UID", uid, flush=True)

# 已存在的 KC* 不重发
r = req("GET", "/rest/v1/listings", params={"select": "id"}, token=token)
existing = set(x["id"] for x in json.loads(r.read().decode()))
print("existing total", len(existing), flush=True)

def parse_qty(hint):
    if not hint: return None
    nums = [int(n) for n in re.findall(r'(\d{3,6})\s*(?:个|只)', str(hint))]
    # "2100个;2200个" → 求和；"40只装"这种箱规不算（<1000 且带"装"字跳过）
    big = []
    for m in re.finditer(r'(\d{3,6})\s*(个|只)', str(hint)):
        v = int(m.group(1))
        tail = str(hint)[m.end():m.end()+2]
        if v < 1000 and '装' in tail: continue
        big.append(v)
    return sum(big) if big else None

rows = []
for r0 in json.load(open("_stock_identify.json")):
    i = r0["info"]
    qty = parse_qty(i.get("qty_hint")) or 100
    cap = (i.get("capacity") or "").strip()
    color = (i.get("colors") or "").strip()
    desc_cn = ((i.get("desc") or "") + (f"；容量{cap}" if cap else "")).strip("； ") or i.get("title_cn","")
    desc_cn = "库存全新，价格面议，欢迎 WhatsApp 询价。" + desc_cn
    desc_en = "Brand-new stock. Price on inquiry — WhatsApp us for a quote." + ((" Capacity " + cap + ".") if cap else "")
    pack = i.get("qty_hint") or ""
    if pack: desc_cn += f"；{pack}"
    rows.append({
        "id": r0["id"],
        "title_cn": i.get("title_cn") or "库存商品",
        "title_en": i.get("title_en") or "Stock lot",
        "cat": "home",
        "belt": "zj",
        "qty": qty, "unit": "pcs",
        "price_was": 0, "price_now": 0,
        "moq": min(qty, 100) if qty >= 100 else 1,
        "cond": "new",
        "brand": (i.get("brand") or "un")[:20],
        "desc_cn": desc_cn[:500],
        "desc_en": desc_en[:500],
        "img": r0["img"],
        "specs": {"cap": cap, "color": color},
        "supplier_name": "圣瓦达供应链",
        "supplier_whatsapp": None,
        "supplier_verified": False,
        "supplier_resp": "—",
        "featured": False,
        "user_id": uid,
    })

missing = [x for x in rows if x["id"] not in existing]
print("to insert", len(missing), flush=True)

ok = 0
B = 50
for s in range(0, len(missing), B):
    batch = missing[s:s + B]
    try:
        req("POST", "/rest/v1/listings", batch, token=token, params={"on_conflict": "id"}, ignore=True)
        ok += len(batch)
        print(f"batch {s // B + 1}: inserted {len(batch)}", flush=True)
    except urllib.error.HTTPError as e:
        print("ERR batch", e.code, e.read().decode()[:400], flush=True)
    time.sleep(0.6)

r = req("GET", "/rest/v1/listings", params={"select": "id"}, token=token)
final = json.loads(r.read().decode())
kc = [x["id"] for x in final if x["id"].startswith("KC")]
print("FINAL total:", len(final), "KC rows:", len(kc), "OK_INSERTED:", ok, flush=True)
