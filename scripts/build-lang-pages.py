#!/usr/bin/env python3
"""Build the language landing pages (docs/<lang>/index.html) and sitemap.xml
from store-listing/store-listings.json. Run from the repo root."""
import json, html, re, os, datetime

BASE = "https://istighfar.yellowlinesa.com"
PLAY = "https://play.google.com/store/apps/details?id=com.yellowline.tasbih"
APPLE = "https://apps.apple.com/app/id6841129856"
HUAWEI = "https://appgallery.huawei.com/app/C120073693"
TODAY = datetime.date.today().isoformat()

LANGS = [  # code, path, native name, dir, og locale
    ("ar", "/", "العربية", "rtl", "ar_SA"),
    ("en", "/en/", "English", "ltr", "en_US"),
    ("id", "/id/", "Bahasa Indonesia", "ltr", "id_ID"),
    ("tr", "/tr/", "Türkçe", "ltr", "tr_TR"),
    ("ur", "/ur/", "اردو", "rtl", "ur_PK"),
    ("bn", "/bn/", "বাংলা", "ltr", "bn_BD"),
    ("fa", "/fa/", "فارسی", "rtl", "fa_IR"),
    ("ha", "/ha/", "Hausa", "ltr", "ha_NG"),
]

UI = {
 "en": dict(get="Get it on", watch_h="⌚ Istighfar Tasbih on your watch",
   watch_p="Count from your wrist without taking out your phone. Your count syncs with the phone app and your statistics.",
   now="Available now", soon="Coming soon",
   apple_p="One-tap counter, a tap every 33, and your daily-goal progress right on the watch face.",
   wear_h="Wear OS watches", wear_p="A Wear OS watch app that syncs with your phone, with a watch-face complication. Coming soon on Google Play.",
   pill="⌚ Also on your watch: Apple Watch • Wear OS", about="About the app", langs="🌍 Available in 8 languages",
   free="Free • No ads • Works offline", privacy="Privacy policy", support="Support",
   kw="istighfar app, tasbih counter, dhikr counter, astaghfirullah reminder, digital tasbih, misbaha, Apple Watch tasbih, Wear OS tasbih, islamic app"),
 "id": dict(get="Unduh di", watch_h="⌚ Tasbih Istigfar di jam tanganmu",
   watch_p="Berzikir dari pergelangan tangan tanpa mengeluarkan ponsel. Hitunganmu tersinkron dengan aplikasi ponsel dan statistikmu.",
   now="Tersedia sekarang", soon="Segera hadir",
   apple_p="Penghitung sekali ketuk, getaran setiap 33, dan kemajuan target harianmu di tampilan jam.",
   wear_h="Jam tangan Wear OS", wear_p="Aplikasi jam Wear OS yang tersinkron dengan ponsel, dengan komplikasi di tampilan jam. Segera hadir di Google Play.",
   pill="⌚ Juga di jam tanganmu: Apple Watch • Wear OS", about="Tentang aplikasi", langs="🌍 Tersedia dalam 8 bahasa",
   free="Tanpa iklan • Bisa offline", privacy="Kebijakan privasi", support="Bantuan",
   kw="aplikasi istigfar, tasbih digital, penghitung zikir, pengingat astagfirullah, tasbih online, aplikasi tasbih, tasbih Apple Watch, tasbih Wear OS"),
 "tr": dict(get="Hemen indir:", watch_h="⌚ İstiğfar Tesbihi saatinde",
   watch_p="Telefonu çıkarmadan bileğinden zikret. Sayın telefon uygulaması ve istatistiklerinle senkronize olur.",
   now="Şimdi mevcut", soon="Yakında",
   apple_p="Tek dokunuşla sayaç, her 33'te titreşim ve günlük hedef ilerlemen saat kadranında.",
   wear_h="Wear OS saatler", wear_p="Telefonla senkronize olan, saat kadranı komplikasyonlu Wear OS saat uygulaması. Yakında Google Play'de.",
   pill="⌚ Saatinde de: Apple Watch • Wear OS", about="Uygulama hakkında", langs="🌍 8 dilde",
   free="Reklamsız • İnternetsiz çalışır", privacy="Gizlilik politikası", support="Destek",
   kw="istiğfar uygulaması, dijital tesbih, zikirmatik, zikir sayacı, estağfirullah hatırlatıcı, tesbih uygulaması, Apple Watch tesbih, Wear OS zikirmatik"),
 "ur": dict(get="ڈاؤن لوڈ کریں", watch_h="⌚ تسبیح استغفار آپ کی گھڑی پر",
   watch_p="فون نکالے بغیر اپنی کلائی سے ذکر کریں۔ آپ کی گنتی فون ایپ اور اعداد و شمار کے ساتھ خود بخود ہم آہنگ ہوتی ہے۔",
   now="ابھی دستیاب", soon="جلد آ رہا ہے",
   apple_p="ایک ٹیپ میں گنتی، ہر ۳۳ پر وائبریشن، اور روزانہ ہدف کی پیش رفت گھڑی کے چہرے پر۔",
   wear_h="Wear OS گھڑیاں", wear_p="Wear OS گھڑیوں کے لیے ایپ جو فون کے ساتھ ہم آہنگ ہوتی ہے، گھڑی کے چہرے پر کمپلیکیشن کے ساتھ۔ جلد Google Play پر۔",
   pill="⌚ آپ کی گھڑی پر بھی: Apple Watch • Wear OS", about="ایپ کے بارے میں", langs="🌍 ۸ زبانوں میں دستیاب",
   free="اشتہارات کے بغیر • انٹرنیٹ کے بغیر چلتی ہے", privacy="رازداری کی پالیسی", support="مدد",
   kw="استغفار ایپ, ڈیجیٹل تسبیح, ذکر کاؤنٹر, استغفراللہ یاد دہانی, تسبیح ایپ, Apple Watch تسبیح, Wear OS تسبیح"),
 "bn": dict(get="ডাউনলোড করুন", watch_h="⌚ আপনার ঘড়িতে ইস্তিগফার তাসবিহ",
   watch_p="ফোন বের না করেই কব্জি থেকে জিকির করুন। আপনার গণনা ফোন অ্যাপ ও পরিসংখ্যানের সাথে সিঙ্ক হয়।",
   now="এখন পাওয়া যাচ্ছে", soon="শীঘ্রই আসছে",
   apple_p="এক ট্যাপে গণনা, প্রতি ৩৩-এ ভাইব্রেশন, আর ঘড়ির মুখে দৈনিক লক্ষ্যের অগ্রগতি।",
   wear_h="Wear OS ঘড়ি", wear_p="ফোনের সাথে সিঙ্ক হওয়া Wear OS ঘড়ির অ্যাপ, ঘড়ির মুখে কমপ্লিকেশনসহ। শীঘ্রই Google Play-তে।",
   pill="⌚ আপনার ঘড়িতেও: Apple Watch • Wear OS", about="অ্যাপ সম্পর্কে", langs="🌍 ৮টি ভাষায়",
   free="বিজ্ঞাপন নেই • ইন্টারনেট ছাড়াই চলে", privacy="গোপনীয়তা নীতি", support="সহায়তা",
   kw="ইস্তিগফার অ্যাপ, ডিজিটাল তাসবিহ, জিকির কাউন্টার, আস্তাগফিরুল্লাহ রিমাইন্ডার, তাসবিহ অ্যাপ, Apple Watch তাসবিহ, Wear OS তাসবিহ"),
 "fa": dict(get="دریافت از", watch_h="⌚ تسبیح استغفار روی ساعت شما",
   watch_p="بدون درآوردن گوشی، از روی مچ ذکر بگویید. شمارش شما با برنامهٔ گوشی و آمارتان همگام می‌شود.",
   now="هم‌اکنون موجود", soon="به‌زودی",
   apple_p="شمارنده با یک ضربه، لرزش در هر ۳۳، و پیشرفت هدف روزانه روی صفحهٔ ساعت.",
   wear_h="ساعت‌های Wear OS", wear_p="برنامهٔ ساعت Wear OS که با گوشی همگام می‌شود، همراه با کامپلیکیشن روی صفحهٔ ساعت. به‌زودی در Google Play.",
   pill="⌚ روی ساعت شما هم: Apple Watch • Wear OS", about="دربارهٔ برنامه", langs="🌍 به ۸ زبان",
   free="بدون تبلیغ • بدون اینترنت کار می‌کند", privacy="سیاست حریم خصوصی", support="پشتیبانی",
   kw="برنامه استغفار, تسبیح دیجیتال, ذکرشمار, یادآور استغفرالله, تسبیح شمار, تسبیح Apple Watch, تسبیح Wear OS"),
 "ha": dict(get="Sauke daga", watch_h="⌚ Carbin Istigfari a agogonka",
   watch_p="Yi zikiri daga wuyan hannunka ba tare da fitar da waya ba. Ƙidayarka tana daidaita da manhajar waya da ƙididdigarka.",
   now="Akwai yanzu", soon="Yana zuwa nan ba da daɗewa ba",
   apple_p="Ƙidaya da taɓawa ɗaya, girgiza a kowace 33, da ci gaban burinka na yau a fuskar agogo.",
   wear_h="Agogon Wear OS", wear_p="Manhajar agogon Wear OS da ke daidaita da waya, tare da complication a fuskar agogo. Nan ba da daɗewa ba a Google Play.",
   pill="⌚ Har ma a agogonka: Apple Watch • Wear OS", about="Game da manhajar", langs="🌍 Akwai a harsuna 8",
   free="Babu talla • Yana aiki ba tare da intanet ba", privacy="Manufar sirri", support="Taimako",
   kw="manhajar istigfari, carbi na zamani, ma'aunin zikiri, tunatarwar astaghfirullah, carbin waya, Apple Watch carbi, Wear OS carbi"),
}

def desc_to_html(text):
    out, items = [], []
    def flush():
        if items:
            out.append("<ul>" + "".join(f"<li>{i}</li>" for i in items) + "</ul>")
            items.clear()
    for raw in text.split("\n"):
        line = raw.strip()
        if not line:
            flush(); continue
        esc = html.escape(line)
        if line.startswith("•"):
            items.append(html.escape(line[1:].strip()))
        elif line.startswith("﴿"):
            flush(); out.append(f'<blockquote lang="ar" dir="rtl">{esc}</blockquote>')
        elif re.match(r"^[^\w\s]", line) and len(line) < 60:
            flush(); out.append(f"<h3>{esc}</h3>")
        else:
            flush(); out.append(f"<p>{esc}</p>")
    flush()
    return "\n      ".join(out)

def alternates():
    a = [f'  <link rel="alternate" hreflang="{c}" href="{BASE}{p}">' for c, p, *_ in LANGS]
    a.append(f'  <link rel="alternate" hreflang="x-default" href="{BASE}/">')
    return "\n".join(a)

ICON = {
 "play": '<svg class="ic" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="#01875f" d="M22.018 13.298l-3.919 2.218-3.515-3.493 3.543-3.521 3.891 2.202a1.49 1.49 0 0 1 0 2.594zM1.337.924a1.486 1.486 0 0 0-.112.568v21.017c0 .217.045.419.124.6l11.155-11.087L1.337.924zm12.207 10.065l3.258-3.238L3.45.195a1.466 1.466 0 0 0-.946-.179l11.04 10.973zm0 2.067l-11 10.933c.298.036.612-.016.906-.183l13.324-7.54-3.23-3.21z"/></svg>',
 "apple": '<svg class="ic" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><path fill="#000" d="M12.152 6.896c-.948 0-2.415-1.078-3.96-1.04-2.04.027-3.91 1.183-4.961 3.014-2.117 3.675-.546 9.103 1.519 12.09 1.013 1.454 2.208 3.09 3.792 3.039 1.52-.065 2.09-.987 3.935-.987 1.831 0 2.35.987 3.96.948 1.637-.026 2.676-1.48 3.676-2.948 1.156-1.688 1.636-3.325 1.662-3.415-.039-.013-3.182-1.221-3.22-4.857-.026-3.04 2.48-4.494 2.597-4.559-1.429-2.09-3.623-2.324-4.39-2.376-2-.156-3.675 1.09-4.61 1.09zM15.53 3.83c.843-1.012 1.4-2.427 1.245-3.83-1.207.052-2.662.805-3.532 1.818-.78.896-1.454 2.338-1.273 3.714 1.338.104 2.715-.688 3.559-1.701"/></svg>',
 "huawei": '<svg class="ic" viewBox="0 0 24 24" width="24" height="24" aria-hidden="true"><rect width="24" height="24" rx="6" fill="#C8102E"/><path fill="#fff" d="M8 6h.6A3.4 3.4 0 0 0 12 9.4 3.4 3.4 0 0 0 15.4 6h.6c0 2.2-1.8 4-4 4S8 8.2 8 6z"/></svg>',
}

def page(code, path, native, d, locale, L):
    u = UI[code]
    title = f"{L['title']} | Istighfar Tasbih"
    short = L["short"]
    play = f"{PLAY}&hl={code}"
    langs = "".join(f'<a href="{p}" hreflang="{c}" lang="{c}"{" aria-current=page" if c==code else ""}>{n}</a>' for c, p, n, *_ in LANGS)
    ld = {
      "@context": "https://schema.org",
      "@type": "MobileApplication",
      "name": L["title"].split(" - ")[0],
      "alternateName": ["Istighfar Tasbih", "مسبحة الاستغفار"],
      "description": short,
      "url": f"{BASE}{path}",
      "inLanguage": code,
      "image": f"{BASE}/assets/icon-512.png",
      "applicationCategory": "LifestyleApplication",
      "operatingSystem": "Android, iOS, watchOS, Wear OS, HarmonyOS",
      "isAccessibleForFree": True,
      "offers": {"@type": "Offer", "price": "0", "priceCurrency": "USD"},
      "installUrl": [play, APPLE, HUAWEI],
      "sameAs": [PLAY, APPLE, HUAWEI],
      "publisher": {"@type": "Organization", "name": "yellowline", "legalName": "MURTAKAZ COMPANY FOR TRADING", "url": "https://yellowlinesa.com/"},
    }
    return f'''<!DOCTYPE html>
<html lang="{code}" dir="{d}">
<head>
  <meta charset="UTF-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>{html.escape(title)}</title>
  <meta name="description" content="{html.escape(short)}">
  <meta name="keywords" content="{html.escape(u['kw'])}">
  <link rel="canonical" href="{BASE}{path}">
{alternates()}
  <link rel="icon" type="image/png" href="/assets/favicon.png">
  <link rel="apple-touch-icon" href="/assets/apple-touch-icon.png">
  <meta name="theme-color" content="#1f5a2e">
  <meta property="og:type" content="website">
  <meta property="og:title" content="{html.escape(L['title'])}">
  <meta property="og:description" content="{html.escape(short)}">
  <meta property="og:url" content="{BASE}{path}">
  <meta property="og:image" content="{BASE}/assets/og.jpg">
  <meta property="og:locale" content="{locale}">
  <meta name="twitter:card" content="summary_large_image">
  <meta name="google-play-app" content="app-id=com.yellowline.tasbih">
  <script type="application/ld+json">{json.dumps(ld, ensure_ascii=False)}</script>
  <style>
    :root {{ --bg:#f5f9f3; --card:#fff; --text:#22311f; --muted:#5f7259; --green:#1f5a2e; --gold:#e0b44a; --line:#dde9d8; }}
    @media (prefers-color-scheme: dark) {{ :root {{ --bg:#0e1a0f; --card:#172617; --text:#e6efe3; --muted:#a2b79c; --green:#8cc97e; --line:#263b25; }} }}
    * {{ box-sizing:border-box; margin:0; padding:0; }}
    body {{ font-family: system-ui, 'Segoe UI', Tahoma, 'Noto Sans', 'Noto Naskh Arabic', 'Noto Sans Bengali', sans-serif; background:var(--bg); color:var(--text); line-height:1.8; }}
    a {{ color:inherit; }}
    .hero {{ background:linear-gradient(160deg,#1f5a2e,#0f3a1c); color:#fff; padding:48px 20px 56px; text-align:center; }}
    .hero img {{ width:104px; height:104px; border-radius:24px; box-shadow:0 12px 30px rgba(0,0,0,.3); }}
    .hero h1 {{ font-size:2rem; margin:16px 0 6px; color:#f1cf74; }}
    .hero p {{ max-width:620px; margin:0 auto; color:#e2efe0; font-size:1.05rem; }}
    .stores {{ display:flex; flex-wrap:wrap; gap:12px; justify-content:center; margin-top:24px; }}
    .store {{ display:inline-flex; align-items:center; gap:10px; background:#fff; color:#1f2a1d; text-decoration:none; padding:10px 18px; border-radius:14px; font-weight:700; width:210px; text-align:start; line-height:1.3; }}
    .store small {{ display:block; font-weight:400; font-size:.75rem; color:#5f6f5b; }}
    .watchpill {{ display:inline-block; margin-top:18px; background:rgba(241,207,116,.16); border:1px solid rgba(241,207,116,.5); color:#f1cf74; padding:8px 18px; border-radius:999px; text-decoration:none; font-weight:700; }}
    .badges {{ margin-top:14px; color:#cfe3cc; font-size:.92rem; }}
    main {{ max-width:900px; margin:0 auto; padding:36px 18px 60px; }}
    h2 {{ color:var(--green); font-size:1.45rem; margin:34px 0 12px; }}
    h3 {{ font-size:1.08rem; margin:18px 0 4px; }}
    main p, main li {{ color:var(--text); }}
    ul {{ padding-inline-start:22px; }}
    .watch {{ display:grid; grid-template-columns:repeat(auto-fit,minmax(260px,1fr)); gap:14px; }}
    .card {{ background:var(--card); border:1px solid var(--line); border-radius:18px; padding:18px; display:flex; gap:16px; align-items:center; }}
    .card img {{ width:116px; height:auto; border-radius:26px; flex:none; background:#000; }}
    .card h3 {{ margin:0 0 4px; }} .card p {{ color:var(--muted); font-size:.95rem; }}
    .tag {{ display:inline-block; font-size:.78rem; font-weight:700; padding:2px 10px; border-radius:999px; margin-bottom:4px; }}
    .tag.on {{ background:#d8f0d2; color:#1f5a2e; }} .tag.soon {{ background:#f6ecd0; color:#7a5a10; }}
    .about {{ background:var(--card); border:1px solid var(--line); border-radius:18px; padding:8px 22px 20px; }}
    blockquote {{ border-inline-start:4px solid var(--gold); padding:12px 16px; margin-top:16px; font-size:1.1rem; }}
    .langs {{ display:flex; flex-wrap:wrap; gap:8px; }}
    .langs a {{ background:var(--card); border:1px solid var(--line); border-radius:999px; padding:6px 14px; text-decoration:none; font-weight:600; }}
    .langs a[aria-current] {{ background:var(--green); color:#fff; border-color:var(--green); }}
    footer {{ text-align:center; color:var(--muted); font-size:.9rem; padding:24px 16px 40px; border-top:1px solid var(--line); }}
    footer a {{ color:var(--green); }}
  </style>
</head>
<body>
  <header class="hero">
    <img src="/assets/icon-512.png" alt="{html.escape(L['title'].split(' - ')[0])}" width="104" height="104">
    <h1>{html.escape(L['title'].split(' - ')[0])}</h1>
    <p>{html.escape(short)}</p>
    <div class="stores">
      <a class="store" href="{play}">{ICON['play']}<span><small>{u['get']}</small>Google Play</span></a>
      <a class="store" href="{APPLE}">{ICON['apple']}<span><small>{u['get']}</small>App Store</span></a>
      <a class="store" href="{HUAWEI}">{ICON['huawei']}<span><small>{u['get']}</small>AppGallery</span></a>
    </div>
    <a class="watchpill" href="#watch">{u['pill']}</a>
    <div class="badges">{u['free']}</div>
  </header>
  <main>
    <h2 id="watch">{u['watch_h']}</h2>
    <p style="color:var(--muted);margin-bottom:14px">{u['watch_p']}</p>
    <div class="watch">
      <div class="card"><img src="/assets/watch-apple.png" alt="Apple Watch" width="116" height="138" loading="lazy"><div><span class="tag on">{u['now']}</span><h3>Apple Watch</h3><p>{u['apple_p']} <a href="{APPLE}">App Store</a></p></div></div>
      <div class="card"><img src="/assets/watch-wear-en.png" alt="Wear OS" width="116" height="116" loading="lazy"><div><span class="tag soon">{u['soon']}</span><h3>{u['wear_h']}</h3><p>{u['wear_p']}</p></div></div>
    </div>

    <h2>{u['about']}</h2>
    <div class="about">
      {desc_to_html(L['description'])}
    </div>

    <h2>{u['langs']}</h2>
    <nav class="langs" aria-label="Languages">{langs}</nav>
  </main>
  <footer>
    <p><a href="/privacy.html">{u['privacy']}</a> • <a href="/support.html">{u['support']}</a> • <a href="mailto:info@yellowlinesa.com">info@yellowlinesa.com</a></p>
    <p>© 2026 yellowline — MURTAKAZ COMPANY FOR TRADING, Jeddah</p>
  </footer>
</body>
</html>
'''

def main():
    data = json.load(open("store-listing/store-listings.json", encoding="utf-8"))
    for code, path, native, d, locale in LANGS:
        if code == "ar":
            continue
        os.makedirs(f"docs/{code}", exist_ok=True)
        open(f"docs/{code}/index.html", "w", encoding="utf-8").write(page(code, path, native, d, locale, data[code]))
    # sitemap with hreflang alternates
    alts = "".join(f'\n    <xhtml:link rel="alternate" hreflang="{c}" href="{BASE}{p}"/>' for c, p, *_ in LANGS) + f'\n    <xhtml:link rel="alternate" hreflang="x-default" href="{BASE}/"/>'
    urls = "".join(f'\n  <url><loc>{BASE}{p}</loc><lastmod>{TODAY}</lastmod><priority>{"1.0" if c=="ar" else "0.9"}</priority>{alts}\n  </url>' for c, p, *_ in LANGS)
    urls += f'\n  <url><loc>{BASE}/privacy.html</loc><lastmod>{TODAY}</lastmod><priority>0.3</priority></url>\n  <url><loc>{BASE}/support.html</loc><lastmod>{TODAY}</lastmod><priority>0.4</priority></url>'
    open("docs/sitemap.xml", "w", encoding="utf-8").write(
        '<?xml version="1.0" encoding="UTF-8"?>\n<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9" xmlns:xhtml="http://www.w3.org/1999/xhtml">' + urls + "\n</urlset>\n")

if __name__ == "__main__":
    main()
