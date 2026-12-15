#!/usr/bin/env python3
"""Fill the App Store listing through the App Store Connect API (no submission).

Reads store-listing/app-store-listings.json and the screenshots in
store-listing/screenshots-store/, then sets: app name/subtitle/privacy URL,
categories, age rating (4+), content rights, free price, availability,
version text (description, keywords, promo text, support URL, copyright),
review contact details, the latest valid build, and iPhone screenshots.

It never submits for review unless SUBMIT=1 is set.

Env: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH, APP_ID, [SUBMIT]
"""
import hashlib, json, os, sys, time
import jwt, requests

API = "https://api.appstoreconnect.apple.com"
APP_ID = os.environ.get("APP_ID", "6841129856")
ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
LIST = json.load(open(os.path.join(ROOT, "store-listing/app-store-listings.json"), encoding="utf-8"))
SHOTS = os.path.join(ROOT, "store-listing/screenshots-store")
SITE = "https://istighfar.yellowlinesa.com/"
LOCALES = {"ar": "ar-SA", "en": "en-US", "id": "id", "tr": "tr"}
problems = []


def token():
    key = open(os.environ["ASC_KEY_PATH"]).read()
    now = int(time.time())
    return jwt.encode({"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100,
                       "aud": "appstoreconnect-v1"}, key, algorithm="ES256",
                      headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"})


S = requests.Session()


def call(method, path, body=None, ok=(200, 201, 204), soft=False):
    S.headers["Authorization"] = "Bearer " + token()
    r = S.request(method, path if path.startswith("http") else API + path, json=body)
    if r.status_code not in ok:
        errs = r.json().get("errors", []) if r.text else []
        msg = f"{method} {path} -> {r.status_code}: " + "; ".join(
            f"{e.get('title')}: {e.get('detail')}" + (" " + json.dumps(e.get("meta"), ensure_ascii=False) if e.get("meta") else "")
            for e in errs)
        if soft:
            print("  ! " + msg[:600]); problems.append(msg[:300]); return None
        sys.exit(msg)
    return r.json() if r.text else {}


def clean(t):
    """App Store text fields reject emoji and some Arabic presentation forms."""
    import re
    t = t.replace("✅", "•").replace("ﷺ", "صلى الله عليه وسلم").replace("﴿", "«").replace("﴾", "»")
    t = re.sub(r"[\U0001F000-\U0001FAFF\u2600-\u27BF\uFE0F\u200D]", "", t)
    t = re.sub(r" {2,}", " ", t).replace(" »", "»")
    return "\n".join(l.strip() for l in t.split("\n"))


def rel(t, i):
    return {"data": {"type": t, "id": i}}


def step(name):
    print(f"\n== {name}")


# ---------- app + version ----------
step("App")
app = call("GET", f"/v1/apps/{APP_ID}")["data"]
primary = app["attributes"].get("primaryLocale")
print("  bundle:", app["attributes"]["bundleId"], "| primary locale:", primary)
call("PATCH", f"/v1/apps/{APP_ID}", {"data": {"type": "apps", "id": APP_ID, "attributes": {
    "contentRightsDeclaration": "DOES_NOT_USE_THIRD_PARTY_CONTENT"}}}, soft=True)

step("Build")
builds = call("GET", f"/v1/builds?filter[app]={APP_ID}&sort=-uploadedDate&limit=10&include=preReleaseVersion")
pre = {i["id"]: i["attributes"]["version"] for i in builds.get("included", []) if i["type"] == "preReleaseVersions"}
build = next((b for b in builds["data"] if b["attributes"]["processingState"] == "VALID"
              and not b["attributes"].get("expired")), None)
if not build:
    sys.exit("No valid build found")
bver = pre.get(build["relationships"]["preReleaseVersion"]["data"]["id"])
print(f"  latest valid build: {bver} ({build['attributes']['version']})")

step("Version")
vers = call("GET", f"/v1/apps/{APP_ID}/appStoreVersions?filter[platform]=IOS")["data"]
editable = [v for v in vers if v["attributes"]["appStoreState"] in
            ("PREPARE_FOR_SUBMISSION", "DEVELOPER_REJECTED", "REJECTED", "METADATA_REJECTED")]
if editable:
    ver = editable[0]
    if ver["attributes"]["versionString"] != bver:
        call("PATCH", f"/v1/appStoreVersions/{ver['id']}", {"data": {"type": "appStoreVersions", "id": ver["id"],
             "attributes": {"versionString": bver}}})
else:
    ver = call("POST", "/v1/appStoreVersions", {"data": {"type": "appStoreVersions",
               "attributes": {"platform": "IOS", "versionString": bver},
               "relationships": {"app": rel("apps", APP_ID)}}})["data"]
VID = ver["id"]
call("PATCH", f"/v1/appStoreVersions/{VID}", {"data": {"type": "appStoreVersions", "id": VID, "attributes": {
    "copyright": "2026 MURTAKAZ COMPANY FOR TRADING", "releaseType": "AFTER_APPROVAL"}}}, soft=True)
call("PATCH", f"/v1/appStoreVersions/{VID}/relationships/build", rel("builds", build["id"]), soft=True)
print(f"  version {bver} -> build attached")

# ---------- app info: name, subtitle, privacy, categories, age rating ----------
step("App info")
infos = call("GET", f"/v1/apps/{APP_ID}/appInfos")["data"]
info = next((i for i in infos if i["attributes"].get("appStoreState", i["attributes"].get("state")) not in
             ("READY_FOR_SALE", "READY_FOR_DISTRIBUTION")), infos[0])
IID = info["id"]
call("PATCH", f"/v1/appInfos/{IID}", {"data": {"type": "appInfos", "id": IID, "relationships": {
    "primaryCategory": rel("appCategories", "LIFESTYLE"),
    "secondaryCategory": rel("appCategories", "REFERENCE")}}}, soft=True)

have = {l["attributes"]["locale"]: l for l in call("GET", f"/v1/appInfos/{IID}/appInfoLocalizations")["data"]}
for k, loc in LOCALES.items():
    L = LIST["listings"][k]
    attrs = {"name": L["name"], "subtitle": L["subtitle"], "privacyPolicyUrl": LIST["privacyUrl"]}
    if loc in have:
        r = call("PATCH", f"/v1/appInfoLocalizations/{have[loc]['id']}", {"data": {
            "type": "appInfoLocalizations", "id": have[loc]["id"], "attributes": attrs}}, soft=True)
    else:
        r = call("POST", "/v1/appInfoLocalizations", {"data": {"type": "appInfoLocalizations",
                 "attributes": {"locale": loc, **attrs}, "relationships": {"appInfo": rel("appInfos", IID)}}}, soft=True)
    print(f"  {loc}: {L['name']} {'OK' if r is not None else 'FAILED'}")

step("Age rating (4+)")
ard = call("GET", f"/v1/appInfos/{IID}/ageRatingDeclaration", soft=True)
if ard:
    a = ard["data"]["attributes"]
    print("  current:", json.dumps(a, ensure_ascii=False))
    BOOL = {"gambling", "lootBox", "unrestrictedWebAccess", "messagingAndChat", "parentalControls",
            "ageAssurance", "userGeneratedContent", "advertising", "healthOrWellnessTopics",
            "seventeenPlus", "gamblingAndContests", "datingAndRelationships", "sharedLocation",
            "socialMedia", "socialMediaAgeRestricted"}
    SKIP = {"kidsAgeBand", "ageRatingOverride", "ageRatingOverrideV2", "koreaAgeRatingOverride",
            "developerAgeRatingInfoUrl", "gracRatingClassificationNumber"}
    new = {}
    for k_, v in a.items():
        if k_ in SKIP:
            continue
        new[k_] = False if (k_ in BOOL or isinstance(v, bool)) else "NONE"
    res = call("PATCH", f"/v1/ageRatingDeclarations/{ard['data']['id']}", {"data": {
        "type": "ageRatingDeclarations", "id": ard["data"]["id"], "attributes": new}}, soft=True)
    print("  4+ set" if res is not None else "  FAILED")

# ---------- version text ----------
step("Version text")
vl = {l["attributes"]["locale"]: l for l in call("GET", f"/v1/appStoreVersions/{VID}/appStoreVersionLocalizations")["data"]}
for k, loc in LOCALES.items():
    L = LIST["listings"][k]
    attrs = {"description": clean(L["description"]), "keywords": L["keywords"],
             "promotionalText": clean(L["promotionalText"]), "supportUrl": SITE + "support.html",
             "marketingUrl": SITE + "i/"}
    if loc in vl:
        r = call("PATCH", f"/v1/appStoreVersionLocalizations/{vl[loc]['id']}", {"data": {
            "type": "appStoreVersionLocalizations", "id": vl[loc]["id"], "attributes": attrs}}, soft=True)
    else:
        r = call("POST", "/v1/appStoreVersionLocalizations", {"data": {"type": "appStoreVersionLocalizations",
                 "attributes": {"locale": loc, **attrs},
                 "relationships": {"appStoreVersion": rel("appStoreVersions", VID)}}}, soft=True)
        if r:
            vl[loc] = r["data"]
    print(f"  {loc}: {'OK' if r is not None else 'FAILED'}")

# ---------- screenshots ----------
step("Screenshots")
SETS = [("APP_IPHONE_67", "iphone69-"), ("APP_WATCH_ULTRA", "watchultra-"), ("APP_WATCH_SERIES_10", "watch10-")]
targets = [l for l in ("ar-SA", primary) if l and l in vl] if os.environ.get("MEDIA", "1") == "1" else []
for loc in dict.fromkeys(targets):
    lid = vl[loc]["id"]
    sets = call("GET", f"/v1/appStoreVersionLocalizations/{lid}/appScreenshotSets")["data"]
    for dtype, prefix in SETS:
        files = sorted(f for f in os.listdir(SHOTS) if f.startswith(prefix) and f.endswith(".png"))
        if not files:
            continue
        sset = next((s for s in sets if s["attributes"]["screenshotDisplayType"] == dtype), None)
        if not sset:
            r = call("POST", "/v1/appScreenshotSets", {"data": {"type": "appScreenshotSets",
                     "attributes": {"screenshotDisplayType": dtype},
                     "relationships": {"appStoreVersionLocalization": rel("appStoreVersionLocalizations", lid)}}}, soft=True)
            if not r:
                print(f"  {loc}: {dtype} not accepted, skipped")
                continue
            sset = r["data"]
        for old in call("GET", f"/v1/appScreenshotSets/{sset['id']}/appScreenshots")["data"]:
            call("DELETE", f"/v1/appScreenshots/{old['id']}", soft=True)
        for f in files:
            data = open(os.path.join(SHOTS, f), "rb").read()
            res = call("POST", "/v1/appScreenshots", {"data": {"type": "appScreenshots",
                       "attributes": {"fileName": f, "fileSize": len(data)},
                       "relationships": {"appScreenshotSet": rel("appScreenshotSets", sset["id"])}}})["data"]
            for op in res["attributes"]["uploadOperations"]:
                part = data[op["offset"]:op["offset"] + op["length"]]
                h = {x["name"]: x["value"] for x in op.get("requestHeaders", [])}
                requests.request(op["method"], op["url"], data=part, headers=h).raise_for_status()
            call("PATCH", f"/v1/appScreenshots/{res['id']}", {"data": {"type": "appScreenshots", "id": res["id"],
                 "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
            print(f"  {loc}: {dtype} {f} uploaded")

# ---------- review details ----------
REVIEW_NOTES = open(os.path.join(ROOT, "store-listing/app-review-notes.txt"), encoding="utf-8").read().strip()[:3990]
step("Review contact")
rd = call("GET", f"/v1/appStoreVersions/{VID}/appStoreReviewDetail", ok=(200, 404), soft=True)
rattrs = {"contactFirstName": "Abdulrahman", "contactLastName": "Al Qahtani", "contactPhone": "+966501731758",
          "contactEmail": "info@yellowlinesa.com", "demoAccountRequired": False,
          "notes": REVIEW_NOTES}
if rd and rd.get("data"):
    call("PATCH", f"/v1/appStoreReviewDetails/{rd['data']['id']}", {"data": {"type": "appStoreReviewDetails",
         "id": rd["data"]["id"], "attributes": rattrs}}, soft=True)
else:
    call("POST", "/v1/appStoreReviewDetails", {"data": {"type": "appStoreReviewDetails", "attributes": rattrs,
         "relationships": {"appStoreVersion": rel("appStoreVersions", VID)}}}, soft=True)
print("  done")

# ---------- review attachment: screen recording ----------
REC = os.path.join(ROOT, "store-listing/app-review-recording.mp4")
if os.path.exists(REC) and os.environ.get("MEDIA", "1") == "1":
    step("Review screen recording")
    rd = call("GET", f"/v1/appStoreVersions/{VID}/appStoreReviewDetail", ok=(200, 404), soft=True)
    rdid = rd and rd.get("data") and rd["data"]["id"]
    if rdid:
        for old in (call("GET", f"/v1/appStoreReviewDetails/{rdid}/appStoreReviewAttachments", soft=True) or {}).get("data", []):
            call("DELETE", f"/v1/appStoreReviewAttachments/{old['id']}", soft=True)
        data = open(REC, "rb").read()
        res = call("POST", "/v1/appStoreReviewAttachments", {"data": {"type": "appStoreReviewAttachments",
                   "attributes": {"fileName": "app-review-recording.mp4", "fileSize": len(data)},
                   "relationships": {"appStoreReviewDetail": rel("appStoreReviewDetails", rdid)}}})["data"]
        for op in res["attributes"]["uploadOperations"]:
            part = data[op["offset"]:op["offset"] + op["length"]]
            h = {x["name"]: x["value"] for x in op.get("requestHeaders", [])}
            requests.request(op["method"], op["url"], data=part, headers=h).raise_for_status()
        call("PATCH", f"/v1/appStoreReviewAttachments/{res['id']}", {"data": {"type": "appStoreReviewAttachments",
             "id": res["id"], "attributes": {"uploaded": True, "sourceFileChecksum": hashlib.md5(data).hexdigest()}}})
        print(f"  uploaded {len(data)//1024} KB")
    else:
        print("  no review detail, skipped")

# ---------- price: free ----------
step("Price (free)")
sched = call("GET", f"/v1/apps/{APP_ID}/appPriceSchedule/manualPrices?limit=1", ok=(200, 404), soft=True)
if sched and sched.get("data"):
    print("  price schedule already set")
else:
    pts = call("GET", f"/v1/apps/{APP_ID}/appPricePoints?filter[territory]=USA&limit=200", soft=True) or {"data": []}
    free = next((p for p in pts["data"] if float(p["attributes"]["customerPrice"]) == 0), None)
    if free:
        call("POST", "/v1/appPriceSchedules", {"data": {"type": "appPriceSchedules", "relationships": {
            "app": rel("apps", APP_ID), "baseTerritory": rel("territories", "USA"),
            "manualPrices": {"data": [{"type": "appPrices", "id": "${p0}"}]}}},
            "included": [{"type": "appPrices", "id": "${p0}", "attributes": {"startDate": None},
                          "relationships": {"appPricePoint": rel("appPricePoints", free["id"])}}]}, soft=True)
        print("  set to free")

# ---------- availability: all territories ----------
step("Availability")
av = call("GET", f"/v1/apps/{APP_ID}/appAvailabilityV2", ok=(200, 404), soft=True)
if av and av.get("data"):
    print("  availability already set")
else:
    terr = call("GET", "/v1/territories?limit=200")["data"]
    inc = [{"type": "territoryAvailabilities", "id": f"${{t{i}}}", "attributes": {"available": True},
            "relationships": {"territory": rel("territories", t["id"])}} for i, t in enumerate(terr)]
    call("POST", "/v2/appAvailabilities", {"data": {"type": "appAvailabilities",
         "attributes": {"availableInNewTerritories": True},
         "relationships": {"app": rel("apps", APP_ID), "territoryAvailabilities": {
             "data": [{"type": "territoryAvailabilities", "id": x["id"]} for x in inc]}}},
         "included": inc}, soft=True)
    print(f"  {len(terr)} territories")

# ---------- exclude China mainland (needs extra government filings) ----------
step("China mainland")
avl = call("GET", f"/v1/apps/{APP_ID}/appAvailabilityV2", ok=(200, 404), soft=True)
if avl and avl.get("data"):
    url = f"/v2/appAvailabilities/{avl['data']['id']}/territoryAvailabilities?limit=200&include=territory"
    tas = call("GET", url, soft=True) or {"data": []}
    for ta in tas["data"]:
        if ta["relationships"]["territory"]["data"]["id"] == "CHN":
            if ta["attributes"].get("available"):
                call("PATCH", f"/v1/territoryAvailabilities/{ta['id']}", {"data": {"type": "territoryAvailabilities",
                     "id": ta["id"], "attributes": {"available": False}}}, soft=True)
                print("  China mainland removed")
            else:
                print("  China mainland already off")

# ---------- optional submit ----------
if os.environ.get("SUBMIT") == "1":
    step("Submit for review")
    # مراجعة سابقة رُفضت/طُلبت فيها معلومات: نعيد إرسالها نفسها (النسخة مرتبطة بها)
    unres = call("GET", f"/v1/reviewSubmissions?filter[app]={APP_ID}&filter[state]=UNRESOLVED_ISSUES", soft=True)
    if unres and unres.get("data"):
        sid = unres["data"][0]["id"]
        call("PATCH", f"/v1/reviewSubmissions/{sid}", {"data": {"type": "reviewSubmissions", "id": sid,
             "attributes": {"submitted": True}}})
        print(f"  resubmitted {sid}")
        open_subs = None
    else:
        open_subs = call("GET", f"/v1/reviewSubmissions?filter[app]={APP_ID}&filter[state]=READY_FOR_REVIEW", soft=True)
    if unres and unres.get("data"):
        pass
    elif open_subs and open_subs.get("data"):
        sub = open_subs["data"][0]
    else:
        sub = call("POST", "/v1/reviewSubmissions", {"data": {"type": "reviewSubmissions",
                   "attributes": {"platform": "IOS"}, "relationships": {"app": rel("apps", APP_ID)}}})["data"]
    if not (unres and unres.get("data")):
        call("POST", "/v1/reviewSubmissionItems", {"data": {"type": "reviewSubmissionItems", "relationships": {
            "reviewSubmission": rel("reviewSubmissions", sub["id"]),
            "appStoreVersion": rel("appStoreVersions", VID)}}})
        call("PATCH", f"/v1/reviewSubmissions/{sub['id']}", {"data": {"type": "reviewSubmissions", "id": sub["id"],
             "attributes": {"submitted": True}}})
        print("  submitted")

print("\n==== Summary")
print("Problems:" if problems else "No problems.")
for p in problems:
    print(" -", p)
print("Still manual in the website: App Privacy ('Data Not Collected').")
