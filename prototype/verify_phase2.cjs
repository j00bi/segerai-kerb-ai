/* Phase 2 verification — real Chromium via Playwright (system binary). */
const fs = require('fs');
const path = require('path');
const { chromium } = require('/home/husni/.hermes/node/lib/node_modules/playwright');

const BASE = 'http://127.0.0.1:8095/index.html';
const OUT = __dirname;
const log = (...a) => console.log(...a);

async function newPage(browser) {
  const ctx = await browser.newContext({ viewport: { width: 1600, height: 1000 } });
  const page = await ctx.newPage();
  const errors = [];
  page.on('pageerror', e => errors.push(String(e)));
  page.on('console', m => { if (m.type() === 'error') errors.push(m.text()); });
  return { ctx, page, errors };
}

async function waitClock(page, ms = 15000) {
  await page.waitForFunction(() => {
    const el = document.getElementById('clk');
    return el && el.textContent !== '-';
  }, null, { timeout: ms });
}

async function statusText(page) {
  return (await page.textContent('#status')) || '';
}

async function run() {
  const browser = await chromium.launch({
    executablePath: '/usr/bin/chromium',
    args: ['--no-sandbox', '--disable-gpu'],
  });
  const results = {};

  /* ---- 1. default stage demo ---- */
  {
    const { ctx, page, errors } = await newPage(browser);
    await page.goto(BASE, { waitUntil: 'load' });
    await waitClock(page);
    await page.waitForTimeout(6000);
    const clk = await page.textContent('#clk');
    const ycap = await page.textContent('#ycap');
    await page.click('#bInj');
    let opened = false;
    try {
      await page.waitForFunction(() => {
        const s = document.getElementById('status').textContent;
        return s.includes('UNVERIFIED') || s.includes('VERIFIED') || s.includes('CRITICAL');
      }, null, { timeout: 90000 });
      opened = true;
    } catch { }
    const status = await statusText(page);
    const card = (await page.textContent('#cardBody')).replace(/\s+/g, ' ').slice(0, 220);
    if (opened) {
      await page.click('#bConf');
      await page.waitForTimeout(500);
    }
    const sign = await page.textContent('#sg');
    await page.screenshot({ path: path.join(OUT, 'shot_default.png') });
    results.default = { clk, ycap, opened, status, sign, card, errors };
    log('DEFAULT', JSON.stringify(results.default));
    await ctx.close();
  }

  /* ---- 2. track mode + mask ---- */
  {
    const { ctx, page, errors } = await newPage(browser);
    await page.goto(BASE + '?source=track&mask=1&seed=7', { waitUntil: 'load' });
    await waitClock(page);
    await page.waitForTimeout(8000);
    const t0 = await page.evaluate(() => window.KERB_TRACK_STATE || null);
    await page.click('#bInj');
    const samples = [];
    let opened = false;
    const started = Date.now();
    while (Date.now() - started < 100000) {
      await page.waitForTimeout(3000);
      const st = await page.evaluate(() => window.KERB_TRACK_STATE || null);
      const status = await statusText(page);
      samples.push({ t: Math.round((Date.now() - started) / 1000), dwell: st && st.dwellMax, nLong: st && st.nLong, queue: st && st.queue_m, confirmed: st && st.confirmed, status });
      if (status.includes('UNVERIFIED') || status.includes('VERIFIED') || status.includes('CRITICAL')) { opened = true; break; }
    }
    const status = await statusText(page);
    const score = await page.textContent('#ms');
    const card = (await page.textContent('#cardBody')).replace(/\s+/g, ' ').slice(0, 260);
    const finalTrack = await page.evaluate(() => window.KERB_TRACK_STATE || null);
    await page.screenshot({ path: path.join(OUT, 'shot_track.png') });
    results.track = { t0, samples, opened, status, score, card, finalTrack, errors };
    log('TRACK opened=' + opened, 'status=' + status, 'score=' + score);
    log('TRACK samples', JSON.stringify(samples.slice(-6)));
    log('TRACK final', JSON.stringify(finalTrack));
    await ctx.close();
  }

  /* ---- 3. mode A ---- */
  {
    const { ctx, page, errors } = await newPage(browser);
    await page.goto(BASE + '?mode=A&seed=7', { waitUntil: 'load' });
    await waitClock(page);
    await page.waitForTimeout(4000);
    await page.click('#bInj');
    await page.waitForTimeout(30000);
    const status = await statusText(page);
    const disabled = await page.evaluate(() => ({
      conf: document.getElementById('bConf').disabled,
      disp: document.getElementById('bDisp').disabled,
      red: document.getElementById('bRed').disabled,
    }));
    await page.screenshot({ path: path.join(OUT, 'shot_modeA.png') });
    results.modeA = { status, disabled, errors };
    log('MODE_A', JSON.stringify(results.modeA));
    await ctx.close();
  }

  /* ---- 4. bench A/B ---- */
  for (const mode of ['A', 'B']) {
    const f = path.join(OUT, `metrics_${mode}_7.json`);
    try { fs.unlinkSync(f); } catch { }
    const { ctx, page, errors } = await newPage(browser);
    await page.goto(`${BASE}?bench=1&mode=${mode}&seed=7&dur=300`, { waitUntil: 'load' });
    const started = Date.now();
    let done = false;
    while (Date.now() - started < 120000) {
      await page.waitForTimeout(1000);
      if (fs.existsSync(f)) { done = true; break; }
    }
    const data = done ? JSON.parse(fs.readFileSync(f, 'utf8')) : null;
    results['bench' + mode] = {
      done,
      obstruction_s: data && data.obstruction_s,
      incidents: data && data.incidents,
      verified: data && data.verified,
      bus_delay_s: data && data.bus_delay_s,
      mean_travel_s: data && data.mean_travel_s,
      interventions: data && data.interventions,
      errors,
    };
    log('BENCH_' + mode, JSON.stringify(results['bench' + mode]));
    await ctx.close();
  }

  fs.writeFileSync(path.join(OUT, 'verify_phase2.json'), JSON.stringify(results, null, 2));
  await browser.close();
  log('DONE');
}

run().catch(e => { console.error('FAIL', e); process.exit(1); });
