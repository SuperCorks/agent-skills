// Capture real screens for the video with Playwright.
//   node scripts/capture.cjs shots.json [name …]
// shots.json: { "base": "https://example.com", "device": "phone" | "desktop",
//   "prepare": ["/welcome:Skip", "/:No thanks"],            // visit a path, click a button/text once if present
//   "shots": [["today", "/today"], ["lab", "/lab/x", {"full": true, "focus": "Goal"}]] }
// Phone captures are 400×860 at 3×; desktop 1440×900 at 2×. Output: public/<dir>/<name>.png (dir = "shots" or "dir" key).
// Before capturing, dismiss consent prompts, onboarding and toasts (prepare + waits): they otherwise land in every shot.
const { chromium } = require('playwright');
const fs = require('fs');
const path = require('path');

(async () => {
  const [cfgPath, ...only] = process.argv.slice(2);
  const cfg = JSON.parse(fs.readFileSync(cfgPath, 'utf8'));
  const phone = cfg.device !== 'desktop';
  const dir = path.join('public', cfg.dir || 'shots');
  fs.mkdirSync(dir, { recursive: true });
  const browser = await chromium.launch(process.env.CHROME ? { executablePath: process.env.CHROME } : {});
  const ctx = await browser.newContext(phone
    ? { viewport: { width: 400, height: 860 }, deviceScaleFactor: 3, isMobile: true, hasTouch: true }
    : { viewport: { width: 1440, height: 900 }, deviceScaleFactor: 2 });
  const page = await ctx.newPage();
  for (const step of cfg.prepare || []) {
    const [p, label] = step.split(':');
    await page.goto(cfg.base + p, { waitUntil: 'load' });
    await page.waitForTimeout(2500);
    const btn = page.getByRole('button', { name: label }).or(page.getByText(label, { exact: true }));
    if (await btn.count()) { await btn.first().click().catch(() => {}); await page.waitForTimeout(6000); }
  }
  for (const [name, url, o = {}] of cfg.shots) {
    if (only.length && !only.includes(name)) continue;
    try {
      const res = await page.goto(cfg.base + url, { waitUntil: 'load', timeout: 45000 });
      await page.waitForTimeout(o.wait ?? 3500);
      if (o.focus) {
        await page.getByText(o.focus).first().evaluate((n) => n.scrollIntoView({ block: 'start' }));
        await page.mouse.wheel(0, -160); await page.waitForTimeout(600);
      }
      await page.screenshot({ path: path.join(dir, `${name}.png`), fullPage: !!o.full });
      console.log(name, res && res.status(), page.url().replace(cfg.base, ''));
    } catch (e) { console.log(name, 'ERR', e.message.split('\n')[0]); }
  }
  await browser.close();
})();
