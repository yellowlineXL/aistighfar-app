#!/usr/bin/env python3
"""Add an App Store Connect user as an internal TestFlight tester.
Env: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH, APP_ID, TESTER_EMAIL, TESTER_FIRST, TESTER_LAST"""
import os, sys, time, jwt, requests
API = "https://api.appstoreconnect.apple.com"
APP = os.environ.get("APP_ID", "6841129856")
def tok():
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
                      open(os.environ["ASC_KEY_PATH"]).read(), algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})
def call(m, p, b=None, ok=(200, 201, 204)):
    r = requests.request(m, API + p, json=b, headers={"Authorization": "Bearer " + tok()})
    if r.status_code not in ok:
        print(f"{m} {p} -> {r.status_code}: {r.text[:800]}")
        return None
    return r.json() if r.text else {}
email = os.environ["TESTER_EMAIL"].strip()
groups = call("GET", f"/v1/apps/{APP}/betaGroups?limit=50")["data"]
g = next((x for x in groups if x["attributes"].get("isInternalGroup")), None)
if not g:
    g = call("POST", "/v1/betaGroups", {"data": {"type": "betaGroups", "attributes": {"name": "Internal Testers",
             "isInternalGroup": True, "hasAccessToAllBuilds": True},
             "relationships": {"app": {"data": {"type": "apps", "id": APP}}}}})["data"]
print("group:", g["attributes"]["name"], g["id"])
ex = call("GET", f"/v1/betaTesters?filter[email]={email}&filter[apps]={APP}")
if ex and ex["data"]:
    tid = ex["data"][0]["id"]
    call("POST", f"/v1/betaGroups/{g['id']}/relationships/betaTesters", {"data": [{"type": "betaTesters", "id": tid}]})
    print("existing tester added to group", tid)
else:
    r = call("POST", "/v1/betaTesters", {"data": {"type": "betaTesters", "attributes": {"email": email,
             "firstName": os.environ.get("TESTER_FIRST", "Tester"), "lastName": os.environ.get("TESTER_LAST", "")},
             "relationships": {"betaGroups": {"data": [{"type": "betaGroups", "id": g["id"]}]}}}})
    if not r:
        sys.exit(1)
    print("tester created & invited", r["data"]["id"])
