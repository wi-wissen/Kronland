import { test, expect } from './fixtures.js';
import { playUrl } from './paths.js';

// Map editor (start menu → Karteneditor): build a 96×96 map without code, check, save, reopen, play a free game on it.
// Software WebGL is slow, hence the long timeouts.
test.setTimeout(300_000);
const SLOW = { timeout: 90_000 };

async function openMenu(page) {
  page.setDefaultTimeout(30_000);
  const errors = [];
  page.on('pageerror', (e) => errors.push(e.message));
  await page.addInitScript(() => { if (!sessionStorage.fresh) { localStorage.clear(); sessionStorage.fresh = '1'; } });
  await page.goto(playUrl('?no-models'));
  await expect(page.getByTestId('menu-editor')).toBeVisible(SLOW);
  return errors;
}

const editorReady = (page) => page.waitForFunction(() => !!window.__kronlandEditor?.sim, null, SLOW);
const phone = (page) => page.viewportSize().width < 900;
const lookAt = async (page, x, y, dist = 34) => {
  await page.evaluate(([x, y, dist]) => { const v = window.__kronlandEditor; v.renderer.rig.dist = dist; v.jumpTo(x, y); }, [x, y, dist]);
  await page.waitForTimeout(700);
  // screenOf() uses the camera of the last drawn frame, which takes long on a slow machine
  const n = await page.evaluate(() => window.__kronlandEditor.renderer.frameNo);
  await page.waitForFunction((n) => window.__kronlandEditor.renderer.frameNo > n + 1, n, SLOW);
};
const posOf = (page, x, y) => page.evaluate(([x, y]) => { const p = window.__kronlandEditor.screenOf(x, y); return { x: p.x, y: p.y }; }, [x, y]);
async function tapTile(page, x, y) {
  const p = await posOf(page, x, y);
  if (phone(page)) await page.touchscreen.tap(p.x, p.y); else await page.mouse.click(p.x, p.y);
  await page.waitForTimeout(200);
}
/** Drag from tile to tile with one finger or the mouse. */
async function dragTile(page, from, to) {
  const a = await posOf(page, ...from), b = await posOf(page, ...to), steps = 8;
  const at = (i) => ({ x: a.x + ((b.x - a.x) * i) / steps, y: a.y + ((b.y - a.y) * i) / steps });
  if (phone(page)) {
    const cdp = await page.context().newCDPSession(page), send = (type, touchPoints) => cdp.send('Input.dispatchTouchEvent', { type, touchPoints });
    // The first moves go out together with the touch: on a slow machine the reply to the touch alone can take so long
    // that the finger counts as resting, and the editor rightly takes that for a long press and drops the stroke
    await Promise.all([send('touchStart', [a]), send('touchMove', [at(1)]), send('touchMove', [at(2)])]);
    for (let i = 3; i <= steps; i++) { await send('touchMove', [at(i)]); await page.waitForTimeout(30); }
    await send('touchEnd', []);
  } else {
    await page.mouse.move(a.x, a.y);
    await page.mouse.down();
    for (let i = 1; i <= steps; i++) { const p = at(i); await page.mouse.move(p.x, p.y); await page.waitForTimeout(30); }
    await page.mouse.up();
  }
  await page.waitForTimeout(300);
}
const things = (page) => page.evaluate(() => window.__kronlandEditor.sim.things);
const tab = async (page, id) => {
  if (phone(page) && !(await page.getByTestId(`editor-tab-${id}`).isVisible())) await page.getByTestId('editor-panel-open').click();
  await page.getByTestId(`editor-tab-${id}`).click();
};
const shot = (page, name) => page.screenshot({ path: test.info().outputPath(`${name}.png`) });

test('Build a map with river, bridge, deposits and bandits, check it, save it and win a free game on it', async ({ page }) => {
  const errors = await openMenu(page);
  await shot(page, 'menu');
  await page.getByTestId('menu-editor').click();
  await editorReady(page);
  await page.getByTestId('editor-new').click();
  await page.getByTestId('editor-new-size').selectOption('96');
  await page.getByTestId('editor-new-create').click();
  await page.waitForFunction(() => window.__kronlandEditor.sim.map.width === 96, null, SLOW);

  // River across the whole map in a few strokes, then the bridge site
  await page.getByTestId('tool-river').click();
  await page.getByTestId('brush-size').fill('1');
  // generous overlap: the ground sinks under the finger, so the same point of the screen soon means another tile
  for (let y = 0; y < 95; y += 8) { await lookAt(page, 48, y + 5, 60); await dragTile(page, [48, y], [48, Math.min(95, y + 12)]); }
  const dry = await page.evaluate(() => { const m = window.__kronlandEditor.sim.map; return Array.from({ length: 96 }, (_, y) => y).filter((y) => m.heights[m.idx(48, y)] >= 0); });
  expect(dry.length, `dry rows: ${dry}`).toBeLessThan(3);
  await page.getByTestId('tool-bridge').click();
  await lookAt(page, 48, 47);
  await tapTile(page, 48, 47);
  expect(await page.evaluate(() => window.__kronlandEditor.sim.bridgeSites.length)).toBe(1);
  await shot(page, 'river');

  // Deposits
  await page.getByTestId('tool-shaft').click();
  await lookAt(page, 32, 22);
  for (const [res, x, y] of [['iron', 32, 18], ['clay', 32, 26]]) { await page.getByTestId('tool-res').selectOption(res); await tapTile(page, x, y); }
  expect(await page.evaluate(() => window.__kronlandEditor.sim.shafts.map((s) => s.res))).toEqual(['iron', 'clay']);

  // Bandit camp with two troops
  await page.getByTestId('tool-building').click();
  await page.getByTestId('thing-type').selectOption('banditCamp');
  await lookAt(page, 36, 60);
  await tapTile(page, 36, 58);
  await page.getByTestId('tool-figure').click();
  await page.getByTestId('thing-owner').selectOption('bandits');
  await tapTile(page, 40, 58);
  await tapTile(page, 40, 61);
  expect((await things(page)).map((t) => t.kind)).toEqual(['building', 'troop', 'troop']);

  // A tower; a second one on top of it is refused and not placed
  await page.getByTestId('tool-building').click();
  await page.getByTestId('thing-type').selectOption('tower');
  await expect(page.getByTestId('thing-owner')).toHaveValue('0');
  await lookAt(page, 26, 24);
  await tapTile(page, 26, 22);
  await tapTile(page, 26, 22);
  await expect(page.getByTestId('editor-refusal')).toBeVisible();
  expect(await things(page)).toHaveLength(4);
  await shot(page, 'placed');

  // Select, drag, change, delete, undo
  await page.getByTestId('tool-select').click();
  await tapTile(page, 26, 22);
  await expect(page.getByTestId('thing-panel')).toBeVisible();
  const before = (await things(page))[3];
  await dragTile(page, [26, 22], [29, 25]);
  const moved = (await things(page))[3];
  expect([moved.x, moved.y]).toEqual([before.x + 3, before.y + 3]);
  await page.getByTestId('thing-state').selectOption('ruin');
  expect((await things(page))[3].state).toBe('ruin');
  await page.getByTestId('thing-remove').click();
  expect(await things(page)).toHaveLength(3);
  await page.getByTestId('editor-undo').click();
  await page.getByTestId('editor-undo').click();
  expect((await things(page))[3]).toMatchObject({ type: 'tower', x: moved.x });

  // Overview map: a tap jumps there
  if (phone(page)) await page.getByTestId('editor-overview-open').click();
  // the map may still be unfolding on a slow machine: measure again before every tap
  await expect(async () => {
    const box = await page.getByTestId('editor-overview-canvas').boundingBox();
    await page.mouse.click(box.x + box.width * 0.8, box.y + box.height * 0.8);
    await page.waitForTimeout(700);
    expect(await page.evaluate(() => window.__kronlandEditor.renderer.rig.target.x)).toBeGreaterThan(60);
  }).toPass(SLOW);
  await shot(page, 'overview');
  if (phone(page)) await page.getByTestId('editor-overview-open').click();

  // Check: uneven at first, fair after the half turn; the crossing stays
  await tab(page, 'check');
  await page.getByTestId('editor-check').click();
  await expect(page.locator('[data-testid^="problem-uneven"]').first()).toBeVisible();
  await shot(page, 'check');
  await tab(page, 'scenario');
  await page.getByTestId('fair-half').click();
  await page.waitForFunction(() => window.__kronlandEditor.sim.shafts.length === 4, null, SLOW);
  await tab(page, 'check');
  await page.getByTestId('editor-check').click();
  await expect(page.locator('[data-testid^="problem-uneven"]')).toHaveCount(0);
  await expect(page.locator('.ed-problem.error')).toHaveCount(0);

  // Save, reload the page: the map is in the list and opens with everything on it
  const built = await things(page);
  await page.getByTestId('editor-save').click();
  await tab(page, 'examples');
  await expect(page.getByTestId('map-list').locator('.mp-row')).toHaveCount(1);
  await page.reload();
  await page.getByTestId('menu-editor').click();
  await editorReady(page);
  await tab(page, 'examples');
  await page.getByTestId('map-list').locator('.mp-pick').click();
  await expect.poll(() => things(page), SLOW).toEqual(built);
  if (phone(page)) await page.locator('.ed-side-head .icon-btn').click();
  await page.getByTestId('editor-back').click();

  // Free game on it, up to the victory
  await page.getByTestId('map-own').click();
  await expect(page.getByTestId('opp-2')).toBeDisabled();
  await page.getByTestId('map-list').scrollIntoViewIfNeeded();
  await shot(page, 'menu-own');
  await page.getByTestId('start').click();
  await page.waitForFunction(() => window.__kronland?.sim?.tick > 5, null, SLOW);
  const game = await page.evaluate(() => { const s = window.__kronland.sim; return { size: s.map.width, ai: s.ai.length, camps: [...s.entities.values()].filter((e) => e.type === 'banditCamp').length, bridges: s.bridgeSites.length }; });
  expect(game).toMatchObject({ size: 96, ai: 1, camps: 2 });
  expect(game.bridges).toBeGreaterThan(0);
  await shot(page, 'free-game');
  await page.evaluate(() => { const s = window.__kronland.sim, hq = [...s.entities.values()].find((e) => e.type === 'headquarters' && e.owner === 1); s.removeEntity(hq); s.checkDefeat(1); });
  await page.waitForFunction(() => { const s = window.__kronland.sim; return s.winner !== null && s.winner === s.players[0].team; }, null, SLOW);
  await expect(page.getByTestId('game-over-title')).toBeVisible(SLOW);
  expect(errors).toEqual([]);
});

test('Open a campaign map with its buildings and figures', async ({ page }) => {
  const errors = await openMenu(page);
  await page.getByTestId('menu-editor').click();
  await editorReady(page);
  await tab(page, 'examples');
  await page.getByTestId('campaign-map-c3').click();
  await expect.poll(async () => (await things(page)).filter((t) => t.kind === 'building').length, SLOW).toBeGreaterThan(0);
  await expect(page.getByTestId('editor-tab-code')).toHaveCount(0);
  await shot(page, 'campaign-map');
  expect(errors).toEqual([]);
});
