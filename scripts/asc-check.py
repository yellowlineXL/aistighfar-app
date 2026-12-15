"""Prints why an App Store version may not be ready to submit (asset states etc.)."""
import os, time, json, jwt, requests
API = "https://api.appstoreconnect.apple.com"
APP_ID = "6841129856"
def tok():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                      open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
def g(p):
    r = requests.get(API + p, headers={"Authorization": "Bearer " + tok()})
    return r.json()
vs = g(f"/v1/apps/{APP_ID}/appStoreVersions?limit=5")["data"]
for v in vs:
    print("VERSION", v["id"], v["attributes"]["versionString"], v["attributes"]["appStoreState"], v["attributes"].get("appVersionState"))
v = vs[0]
for loc in g(f"/v1/appStoreVersions/{v['id']}/appStoreVersionLocalizations")["data"]:
    for s in g(f"/v1/appStoreVersionLocalizations/{loc['id']}/appScreenshotSets")["data"]:
        shots = g(f"/v1/appScreenshotSets/{s['id']}/appScreenshots")["data"]
        print(loc["attributes"]["locale"], s["attributes"]["screenshotDisplayType"],
              [ (x["attributes"]["fileName"], (x["attributes"].get("assetDeliveryState") or {}).get("state"),
                 (x["attributes"].get("assetDeliveryState") or {}).get("errors")) for x in shots])
rd = g(f"/v1/appStoreVersions/{v['id']}/appStoreReviewDetail")
if rd.get("data"):
    for a in g(f"/v1/appStoreReviewDetails/{rd['data']['id']}/appStoreReviewAttachments")["data"]:
        print("ATTACH", a["attributes"]["fileName"], a["attributes"].get("assetDeliveryState"))
for st in ["READY_FOR_REVIEW", "UNRESOLVED_ISSUES", "WAITING_FOR_REVIEW", "IN_REVIEW", "COMPLETE", "CANCELING"]:
    for s in g(f"/v1/reviewSubmissions?filter[app]={APP_ID}&filter[state]={st}")["data"]:
        print("SUB", st, s["id"], s["attributes"])
        print("  items", json.dumps(g(f"/v1/reviewSubmissions/{s['id']}/items")["data"])[:600])
b = g(f"/v1/appStoreVersions/{v['id']}/build")
print("BUILD", json.dumps(b.get("data", {}).get("attributes", {}))[:400])
print("PRIVACY? appDataUsages not in public API; check website.")
battrs = b.get("data", {}).get("attributes", {})
print("BUILD processing:", battrs.get("processingState"), "encryption:", battrs.get("usesNonExemptEncryption"))
bid = b.get("data", {}).get("id")
if bid and battrs.get("usesNonExemptEncryption") is None:
    r = requests.patch(API + f"/v1/builds/{bid}", headers={"Authorization": "Bearer " + tok()},
                       json={"data": {"type": "builds", "id": bid, "attributes": {"usesNonExemptEncryption": False}}})
    print("SET encryption=false ->", r.status_code, r.text[:300])
# full error text of a submit attempt
sid = "06bd1f0d-f680-403c-ba93-2629622be982"
r = requests.patch(API + f"/v1/reviewSubmissions/{sid}", headers={"Authorization": "Bearer " + tok()},
                   json={"data": {"type": "reviewSubmissions", "id": sid, "attributes": {"submitted": True}}})
print("RESUBMIT ->", r.status_code, r.text[:1500])
