// 实测：playwright-core 驱动本机 Chrome 走查 demo 应用的正常/超时/错误/浮层分支，并注入 axe-core 做可访问性检查
import { chromium } from 'playwright-core';
import { readFileSync, writeFileSync, mkdirSync } from 'node:fs';
const BASE = process.env.BASE || 'http://localhost:8807/samples/demo-app/';
const SHOT = new URL('../screenshots/trial/', import.meta.url); mkdirSync(SHOT, { recursive: true });
const axeSrc = readFileSync(new URL('./node_modules/axe-core/axe.min.js', import.meta.url), 'utf8');
const t0 = Date.now();
const browser = await chromium.launch({ executablePath: '/usr/bin/google-chrome', args: ['--no-sandbox'] });
const res = { branches: {}, findings: [] };
async function fresh(route) {
  const ctx = await browser.newContext({ viewport: { width: 420, height: 640 } });
  const page = await ctx.newPage();
  if (route) await page.route('**/api/submit.json', route);
  await page.goto(BASE); return { ctx, page };
}
const vis = (p, sel) => p.locator(sel).evaluate(e => getComputedStyle(e).display !== 'none');
// 1 正常
{ const { ctx, page } = await fresh();
  await page.click('#go'); await page.waitForSelector('#done.on', { timeout: 5000 });
  const exits = await page.locator('#done a, #done button').count();
  await page.screenshot({ path: new URL('normal-done.png', SHOT).pathname });
  res.branches.normal = { reached: 'done', exits };
  if (!exits) res.findings.push({ sev: 'P1', state: 'done', rule: 'dead_end', evidence: '成功页 0 个链接/按钮' });
  await ctx.close(); }
// 2 超时：请求永不返回
{ const { ctx, page } = await fresh(() => {});
  await page.click('#go'); await page.waitForTimeout(6000);
  const stuck = await vis(page, '#loading');
  await page.screenshot({ path: new URL('timeout-stuck.png', SHOT).pathname });
  res.branches.timeout = { waited_ms: 6000, still_loading: stuck };
  if (stuck) res.findings.push({ sev: 'P0', state: 'loading', rule: 'no_timeout', evidence: '请求挂起 6 s 后仍是加载态，无提示无重试' });
  await ctx.close(); }
// 3 错误：接口 500
{ const { ctx, page } = await fresh(r => r.fulfill({ status: 500, body: 'err' }));
  const errs = []; page.on('pageerror', e => errs.push(String(e).slice(0, 80)));
  await page.click('#go'); await page.waitForTimeout(1500);
  const stuck = await vis(page, '#loading');
  res.branches.error = { still_loading: stuck, page_errors: errs.length };
  if (stuck) res.findings.push({ sev: 'P0', state: 'loading', rule: 'no_error', evidence: '接口 500 后停在加载态（未捕获异常 ' + errs.length + ' 个）' });
  await ctx.close(); }
// 4 浮层：Esc 与点击遮罩能否关闭
{ const { ctx, page } = await fresh();
  await page.click('text=查看须知'); await page.keyboard.press('Escape'); await page.mouse.click(10, 10);
  const open = await vis(page, '#modal');
  await page.screenshot({ path: new URL('modal-trap.png', SHOT).pathname });
  res.branches.modal = { still_open_after_esc_and_backdrop: open };
  if (open) res.findings.push({ sev: 'P1', state: 'modal', rule: 'no_back', evidence: 'Esc 和点击遮罩都关不掉须知浮层' });
  // 5 axe
  await page.reload(); await page.addScriptTag({ content: axeSrc });
  const ax = await page.evaluate(async () => { const r = await window.axe.run(document); return r.violations.map(v => ({ id: v.id, impact: v.impact, nodes: v.nodes.length })); });
  res.axe = ax; ax.forEach(v => res.findings.push({ sev: v.impact === 'critical' || v.impact === 'serious' ? 'P1' : 'P2', state: 'form', rule: 'a11y:' + v.id, evidence: v.nodes + ' 个节点' }));
  await ctx.close(); }
await browser.close();
res.seconds = (Date.now() - t0) / 1000; res.playwright = '1.66.0'; res.axe_core = JSON.parse(readFileSync(new URL('./node_modules/axe-core/package.json', import.meta.url))).version;
writeFileSync(new URL('./t2_out.json', import.meta.url), JSON.stringify(res, null, 1));
console.log(JSON.stringify(res, null, 1));
