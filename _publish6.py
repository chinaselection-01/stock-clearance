#!/usr/bin/env python3
# Publish corrected listings to Supabase.
# - single anonymous signup (one uid)
# - on_conflict=id + resolution=ignore  => existing 35 buggy rows skipped, 158 missing inserted
import json, urllib.request, urllib.parse, time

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

# 1) anonymous signup -> one token/uid for all rows
def signup():
    r = req("POST", "/auth/v1/signup", {"is_anonymous": True})
    j = json.loads(r.read().decode())
    return j["access_token"], j["user"]["id"]

token, uid = signup()
print("UID", uid)

# 2) existing ids
r = req("GET", "/rest/v1/listings", params={"select": "id"}, token=token)
existing = set(x["id"] for x in json.loads(r.read().decode()))
print("existing total", len(existing))

# 3) load data, set user_id, exclude existing (precise counts)
data = json.load(open("_listings_to_publish.json"))
rows = [x for x in data if x["id"] not in existing]
for x in rows:
    x["user_id"] = uid
print("to insert", len(rows))

# 4) batch insert (100/batch)
B = 100
ok = 0
for i in range(0, len(rows), B):
    batch = rows[i:i + B]
    try:
        req("POST", "/rest/v1/listings", batch, token=token,
            params={"on_conflict": "id"}, ignore=True)
        ok += len(batch)
        print(f"batch {i // B + 1}: inserted {len(batch)}")
    except urllib.error.HTTPError as e:
        print("ERR batch", i // B + 1, e.code, e.read().decode()[:400])
    time.sleep(0.6)

# 5) verify final count
r = req("GET", "/rest/v1/listings", params={"select": "id"}, token=token)
final = json.loads(r.read().decode())
mine = [x["id"] for x in final if x["id"][:2] in ("YW", "WC", "GB", "KT")]
print("FINAL listings_public/mine:", len(final), "MINE", len(mine))
print("OK_INSERTED", ok)
