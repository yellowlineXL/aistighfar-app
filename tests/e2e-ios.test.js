// اختبار نسخة الآيفون: محاكاة إضافات iOS (بدون ويدجت ولا مُحيل تثبيت ولا منبهات دقيقة).
// التشغيل: (cd www && python3 -m http.server 8765 &) && node tests/e2e-ios.test.js http://localhost:8765
const { chromium } = require('playwright');
const assert = require('assert');
const ROOT = process.argv[2];

const MOCK = () => {
  const log = (window.__log = []);
  const listeners = {};
  const unimplemented = async () => { const e = new Error('not implemented'); e.code = 'UNIMPLEMENTED'; throw e; };
  const P = {
    LocalNotifications: {
      checkPermissions: async () => ({ display: 'granted' }), requestPermissions: async () => ({ display: 'granted' }),
      createChannel: unimplemented, deleteChannel: unimplemented, // القنوات غير موجودة في iOS
      checkExactNotificationSetting: unimplemented, changeExactNotificationSetting: unimplemented,
      getPending: async () => ({ notifications: (window.__pending || []).map((id) => ({ id })) }),
      cancel: async (o) => { const ids = o.notifications.map((x) => x.id); window.__pending = (window.__pending || []).filter((i) => !ids.includes(i)); },
      schedule: async (o) => {
        o.notifications.forEach((x) => (window.__pending = (window.__pending || []).concat(x.id)));
        if ((window.__pending || []).length > 64) throw new Error('iOS limit exceeded: ' + window.__pending.length);
        window.__lastSchedule = (window.__lastSchedule || []).concat(o.notifications);
      },
      addListener: async () => ({ remove() {} })
    },
    Haptics: { impact: async () => {}, notification: async () => {} },
    App: { addListener: async (n, fn) => { listeners[n] = fn; return { remove() {} }; } },
    Share: { share: async (o) => { window.__shared = o; } },
    Filesystem: { writeFile: async (o) => ({ uri: 'file:///cache/' + o.path }) }
  };
  window.Capacitor = {
    isNativePlatform: () => true,
    getPlatform: () => 'ios',
    isPluginAvailable: (n) => n in P,
    Plugins: new Proxy(P, { get: (t, k) => (k in t ? t[k] : {}) }) // مثل Capacitor: إضافة غير موجودة لا تُرجع undefined
  };
  window.__fire = (n, arg) => listeners[n] && listeners[n](arg);
};

(async () => {
  const b = await chromium.launch();
  const ctx = await b.newContext({ viewport: { width: 390, height: 844 }, timezoneId: 'Asia/Riyadh', locale: 'ar-SA' });
  await ctx.route('**/js/config.js', (r) => r.fulfill({ contentType: 'application/javascript',
    body: `window.APP_CONFIG={firebase:false,providers:[],shareBase:'',playUrl:'https://play.google.com/store/apps/details?id=com.yellowline.tasbih',appStoreUrl:'https://apps.apple.com/app/id123456789',privacyUrl:'',version:'ios-test'};` }));
  const p = await ctx.newPage();
  const errs = [];
  p.on('pageerror', (e) => errs.push(e.message));
  await p.addInitScript(MOCK);
  await p.goto(ROOT + '/index.html');
  await p.waitForTimeout(600);
  const ok = (name) => console.log('✓', name);

  assert.equal(await p.evaluate(() => App.isIOS()), true);
  assert.equal(await p.evaluate(() => App.widget.available()), false);
  ok('المنصة iOS والويدجت غير متاح');

  // تذكير كل ٥ دقائق = مئات الإشعارات؛ iOS يقبل ٦٤ فقط
  const r1 = await p.evaluate(async () => {
    const r = App.state.reminders;
    r.enabled = true; r.sound = 'voice'; r.times = ['09:00'];
    r.interval = Object.assign({}, r.interval, { on: true, min: 5 });
    r.window = { start: '00:00', end: '23:59' };
    App.saveNow();
    const info = await App.notify.reschedule({ force: true });
    const items = window.__lastSchedule;
    return { info, n: items.length, pending: window.__pending.length, sounds: [...new Set(items.map((x) => x.sound))], hasOn: items.some((x) => x.schedule && x.schedule.on) };
  });
  assert.ok(!r1.info.error, r1.info.error);
  assert.ok(r1.pending <= 61, 'pending ' + r1.pending);
  assert.ok(r1.hasOn, 'التذكير اليومي الاحتياطي موجود');
  assert.deepEqual(r1.sounds, ['astaghfar.wav']);
  ok(`الجدولة ضمن حد iOS (${r1.pending} إشعار) وكلها بصوت «أستغفر الله»`);

  const r2 = await p.evaluate(async () => {
    window.__lastSchedule = [];
    App.state.reminders.sound = 'silent'; App.saveNow();
    await App.notify.reschedule({ force: true });
    const silent = [...new Set(window.__lastSchedule.map((x) => x.sound === undefined ? 'none' : x.sound))];
    window.__lastSchedule = [];
    App.state.reminders.sound = 'vibrate'; App.saveNow();
    await App.notify.reschedule({ force: true });
    const vib = [...new Set(window.__lastSchedule.map((x) => x.sound))];
    return { silent, vib };
  });
  assert.deepEqual(r2.silent, ['none']);
  assert.deepEqual(r2.vib, ['silence.wav']);
  ok('الصامت بدون صوت، والاهتزاز بصوت صامت');

  const t = await p.evaluate(async () => {
    App.state.reminders.sound = 'voice'; App.saveNow();
    window.__lastSchedule = [];
    const res = await App.notify.test();
    return { res, n: window.__lastSchedule[0] };
  });
  assert.equal(t.res.ok, true);
  assert.equal(t.n.sound, 'astaghfar.wav');
  ok('إشعار التجربة يعمل بصوت «أستغفر الله»');

  await p.click('button[data-tab="settings"]');
  await p.waitForTimeout(300);
  assert.equal(await p.locator('#widgetBtn').isVisible(), false);
  assert.equal(await p.locator('#batteryBtn').isVisible(), false);
  assert.equal(await p.locator('#exactRow').isVisible(), false);
  ok('أزرار أندرويد (الويدجت، البطارية، المنبهات الدقيقة) مخفية');

  await p.evaluate(() => App.share.app());
  const shared = await p.evaluate(() => window.__shared);
  assert.equal(shared.url, 'https://apps.apple.com/app/id123456789');
  ok('مشاركة التطبيق ترسل رابط App Store');

  // دورة الحياة بدون ويدجت: الخروج والعودة لا يسببان أخطاء
  await p.evaluate(() => { window.__fire('appStateChange', { isActive: false }); window.__fire('appStateChange', { isActive: true }); });
  await p.waitForTimeout(300);

  assert.deepEqual(errs, [], 'أخطاء: ' + errs.join(' | '));
  console.log('\nلا أخطاء في الصفحة');
  await b.close();
})().catch((e) => { console.error('✗', e.message); process.exit(1); });
