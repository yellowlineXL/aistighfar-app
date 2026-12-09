#!/usr/bin/env python3
"""توقيع نسخة الآيفون في GitHub Actions عبر App Store Connect API (بدون Mac ولا أجهزة مسجّلة).

  setup   : ينشئ شهادة توزيع مؤقتة + ملفات تعريف App Store للتطبيق والويدجت ويثبّتها.
  cleanup : يلغي الشهادة المؤقتة (النسخ المرفوعة لـ TestFlight/App Store لا تتأثر).

المتغيرات: ASC_KEY_ID, ASC_ISSUER_ID, ASC_KEY_PATH, TEAM_ID, RUNNER_TEMP
شرط لمرة واحدة في developer.apple.com: مجموعة التطبيقات group.com.yellowline.tasbih
مربوطة بكل المعرّفات في TARGETS (التطبيق، الويدجت، الساعة، تعقيدة الساعة).
"""
import base64
import json
import os
import plistlib
import subprocess
import sys
import time
import urllib.error
import urllib.parse
import urllib.request

import jwt
from cryptography import x509
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from cryptography.hazmat.primitives.serialization import pkcs12
from cryptography.x509.oid import NameOID

API = "https://api.appstoreconnect.apple.com/v1"
TARGETS = {
    "com.yellowline.tasbih": ("Tasbih App", "Tasbih AppStore App"),
    "com.yellowline.tasbih.widget": ("Tasbih Widget", "Tasbih AppStore Widget"),
    "com.yellowline.tasbih.watchkitapp": ("Tasbih Watch", "Tasbih AppStore Watch"),
    "com.yellowline.tasbih.watchkitapp.complication": ("Tasbih Watch Complication", "Tasbih AppStore Complication"),
}
TMP = os.environ.get("RUNNER_TEMP", "/tmp")
STATE = os.path.join(TMP, "ios-signing.json")
KEYCHAIN = os.path.join(TMP, "signing.keychain-db")


def token():
    key = open(os.environ["ASC_KEY_PATH"]).read()
    now = int(time.time())
    return jwt.encode(
        {"iss": os.environ["ASC_ISSUER_ID"], "iat": now, "exp": now + 1100, "aud": "appstoreconnect-v1"},
        key, algorithm="ES256", headers={"kid": os.environ["ASC_KEY_ID"], "typ": "JWT"},
    )


def api(method, path, body=None):
    url = path if path.startswith("http") else API + path
    data = json.dumps(body).encode() if body is not None else None
    req = urllib.request.Request(url, data=data, method=method, headers={
        "Authorization": "Bearer " + token(), "Content-Type": "application/json"})
    try:
        with urllib.request.urlopen(req) as r:
            raw = r.read()
            return json.loads(raw) if raw else {}
    except urllib.error.HTTPError as e:
        msg = e.read().decode(errors="replace")
        raise SystemExit(f"API {method} {path} -> {e.code}: {msg}")


def sh(*args, check=True):
    print("+", " ".join(a if "pass" not in a else "***" for a in args))
    return subprocess.run(args, check=check)


def bundle_id(identifier, name):
    r = api("GET", f"/bundleIds?filter[identifier]={identifier}&filter[platform]=IOS")
    hit = [b for b in r["data"] if b["attributes"]["identifier"] == identifier]
    if hit:
        return hit[0]["id"]
    print(f"creating bundle id {identifier}")
    r = api("POST", "/bundleIds", {"data": {"type": "bundleIds", "attributes": {
        "identifier": identifier, "name": name, "platform": "IOS"}}})
    return r["data"]["id"]


def ensure_app_groups(bid):
    caps = api("GET", f"/bundleIds/{bid}/bundleIdCapabilities")["data"]
    if any(c["attributes"]["capabilityType"] == "APP_GROUPS" for c in caps):
        return
    print("enabling APP_GROUPS capability")
    api("POST", "/bundleIdCapabilities", {"data": {"type": "bundleIdCapabilities",
        "attributes": {"capabilityType": "APP_GROUPS"},
        "relationships": {"bundleId": {"data": {"type": "bundleIds", "id": bid}}}}})


def setup():
    # 1) شهادة توزيع مؤقتة
    key = rsa.generate_private_key(public_exponent=65537, key_size=2048)
    csr = (x509.CertificateSigningRequestBuilder()
           .subject_name(x509.Name([x509.NameAttribute(NameOID.COMMON_NAME, "Tasbih CI")]))
           .sign(key, hashes.SHA256()))
    csr_pem = csr.public_bytes(serialization.Encoding.PEM).decode()
    r = api("POST", "/certificates", {"data": {"type": "certificates", "attributes": {
        "certificateType": "DISTRIBUTION", "csrContent": csr_pem}}})
    cert_id = r["data"]["id"]
    json.dump({"cert_id": cert_id}, open(STATE, "w"))
    cert = x509.load_der_x509_certificate(base64.b64decode(r["data"]["attributes"]["certificateContent"]))
    print("certificate:", cert.subject.rfc4514_string())

    # 2) سلسلة مفاتيح مؤقتة + الشهادة
    pw = base64.b16encode(os.urandom(12)).decode()
    enc = (serialization.PrivateFormat.PKCS12.encryption_builder()
           .kdf_rounds(50000)
           .key_cert_algorithm(pkcs12.PBES.PBESv1SHA1And3KeyTripleDESCBC)
           .hmac_hash(hashes.SHA1())
           .build(pw.encode()))
    p12 = os.path.join(TMP, "dist.p12")
    open(p12, "wb").write(pkcs12.serialize_key_and_certificates(b"Tasbih CI", key, cert, None, enc))
    sh("security", "create-keychain", "-p", pw, KEYCHAIN)
    sh("security", "set-keychain-settings", "-lut", "21600", KEYCHAIN)
    sh("security", "unlock-keychain", "-p", pw, KEYCHAIN)
    wwdr = os.path.join(TMP, "AppleWWDRCAG3.cer")
    urllib.request.urlretrieve("https://www.apple.com/certificateauthority/AppleWWDRCAG3.cer", wwdr)
    sh("security", "import", wwdr, "-k", KEYCHAIN, "-T", "/usr/bin/codesign", check=False)
    sh("security", "import", p12, "-k", KEYCHAIN, "-P", pw, "-T", "/usr/bin/codesign", "-T", "/usr/bin/security")
    sh("security", "set-key-partition-list", "-S", "apple-tool:,apple:,codesign:", "-s", "-k", pw, KEYCHAIN)
    existing = subprocess.run(["security", "list-keychains", "-d", "user"], capture_output=True, text=True).stdout
    kcs = [k.strip().strip('"') for k in existing.split() if k.strip()]
    sh("security", "list-keychains", "-d", "user", "-s", KEYCHAIN, *kcs)
    os.remove(p12)

    # 3) معرّفات وملفات تعريف App Store
    dirs = [os.path.expanduser("~/Library/MobileDevice/Provisioning Profiles"),
            os.path.expanduser("~/Library/Developer/Xcode/UserData/Provisioning Profiles")]
    for d in dirs:
        os.makedirs(d, exist_ok=True)
    for identifier, (name, profile_name) in TARGETS.items():
        bid = bundle_id(identifier, name)
        ensure_app_groups(bid)
        old = api("GET", f"/profiles?filter[name]={urllib.parse.quote(profile_name)}")["data"]
        for p in old:
            api("DELETE", f"/profiles/{p['id']}")
        r = api("POST", "/profiles", {"data": {"type": "profiles",
            "attributes": {"name": profile_name, "profileType": "IOS_APP_STORE"},
            "relationships": {
                "bundleId": {"data": {"type": "bundleIds", "id": bid}},
                "certificates": {"data": [{"type": "certificates", "id": cert_id}]}}}})
        content = base64.b64decode(r["data"]["attributes"]["profileContent"])
        uuid = r["data"]["attributes"]["uuid"]
        # تأكد أن الملف يحتوي مجموعة التطبيقات (تُضبط مرة واحدة من موقع Apple)
        xml = content[content.find(b"<?xml"):content.rfind(b"</plist>") + 8]
        ent = plistlib.loads(xml).get("Entitlements", {})
        groups = ent.get("com.apple.security.application-groups", [])
        if "group.com.yellowline.tasbih" not in groups:
            raise SystemExit(
                f"::error::ملف التعريف {profile_name} لا يحتوي group.com.yellowline.tasbih. "
                f"اربط مجموعة التطبيقات بالمعرّف {identifier} في developer.apple.com ثم أعد البناء.")
        for d in dirs:
            open(os.path.join(d, f"{uuid}.mobileprovision"), "wb").write(content)
        print(f"profile {profile_name} -> {uuid}")


def cleanup():
    try:
        state = json.load(open(STATE))
    except Exception:
        state = {}
    if state.get("cert_id"):
        try:
            api("DELETE", f"/certificates/{state['cert_id']}")
            print("temporary certificate revoked")
        except SystemExit as e:
            print(e)
    subprocess.run(["security", "delete-keychain", KEYCHAIN], check=False)


if __name__ == "__main__":
    {"setup": setup, "cleanup": cleanup}[sys.argv[1]]()
