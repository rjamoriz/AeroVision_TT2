'use strict';
const {test} = require('node:test');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const vm = require('node:vm');

function harness() {
  const html = fs.readFileSync('index.html', 'utf8');
  const elements = {};
  const context2d = new Proxy({}, {get: () => () => {}});
  for (const match of html.matchAll(/id="([^"]+)"/g)) {
    elements[match[1]] = {
      value: '', textContent: '', disabled: false, hidden: false,
      width: 640, height: 360, videoWidth: 640, videoHeight: 360,
      classList: {toggle() {}}, setAttribute() {}, removeAttribute(key) { delete this[key]; },
      getContext: () => context2d, drawImage() {}, toDataURL: () => 'frame',
      getBoundingClientRect: () => ({left: 0, top: 0, width: 640, height: 360}),
      addEventListener(name, fn) { this['on' + name] = fn; },
      appendChild() {}, play: async () => {}
    };
  }
  Object.assign(elements.length, {value: '0.5'});
  for (const [id, value] of Object.entries({threshold:'25', mincomp:'8', closing:'0', cd:'0.65', speed:'40', rho:'1.225', name:'Baseline', duration:'30', facing:'LEFT', gridSpacing:'0.02', upstream:'1', downstream:'2', transverse:'1'})) elements[id].value = value;
  let processHandler = async () => ({pixels: 10000, clipped: false, overlay: 'overlay'});
  let backgroundHandler = async () => ({ok: true, background_id:'background-1'});
  let sideHandler = async p => ({...p, grid_preview:'grid', source_overlay:'side-overlay',
    grid_shape_yx:[40,80], h_m:.02, transform:{mirrored:false},
    diagnostics:{changed_solid_fraction:0,source_components:1,grid_components:1,
      source_holes:1,grid_holes:1,topology_changed:false}});
  let processCalls = 0;
  const track = {settings: {deviceId: 'camera', width: 640, height: 360, resizeMode: 'none'},
    getSettings() { return this.settings; },
    stop() {}, addEventListener(name, fn) { this['on' + name] = fn; }};
  const stream = {getTracks: () => [track], getVideoTracks: () => [track]};
  const sandbox = {
    document: {getElementById: id => elements[id], createElement: () => ({appendChild() {}})},
    navigator: {mediaDevices: {getUserMedia: async () => stream}},
    fetch: async (path, options) => {
      let data;
      if (path === '/process') { processCalls++; data = await processHandler(); }
      else if (path === '/side/map') { data = await sideHandler(JSON.parse(options.body)); }
      else { data = await backgroundHandler(); }
      return {ok: true, json: async () => data};
    },
    requestAnimationFrame() {},
    setTimeout: (fn, ms) => setTimeout(fn, Math.min(ms, 2)),
    setInterval: (fn, ms) => setInterval(fn, Math.min(ms, 2)), clearInterval,
    performance, Date, console, Blob, URL
  };
  const ctx = vm.createContext(sandbox);
  vm.runInContext(html.match(/<script>([\s\S]*?)<\/script>/)[1], ctx);
  return {
    elements, track, ctx, get processCalls() { return processCalls; },
    process(fn) { processHandler = fn; }, background(fn) { backgroundHandler = fn; },
    side(fn) { sideHandler = fn; },
    get: expression => vm.runInContext(expression, ctx),
    stop: () => elements.stop.onclick()
  };
}
const wait = ms => new Promise(resolve => setTimeout(resolve, ms));
async function until(fn) {
  for (let i = 0; i < 200; i++) { if (fn()) return; await wait(2); }
  throw Error('Timed out waiting for browser state');
}
function calibrate(h) {
  h.elements.cal.onclick();
  h.elements.view.onclick({clientX: 100, clientY: 100});
  h.elements.view.onclick({clientX: 200, clientY: 100});
}

test('switches discard recordings, invalidate setups and reject stale FRONT responses', async () => {
  const h = harness();
  try {
    assert.equal(h.elements.lifecycle.textContent, '');
    await h.elements.start.onclick();
    assert.equal(h.elements.lifecycle.textContent, 'VIEW_SELECTED');
    await h.elements.bg.onclick();
    assert.equal(h.elements.lifecycle.textContent, 'BACKGROUND_READY');
    calibrate(h);
    await until(() => h.elements.lifecycle.textContent === 'READY');
    h.elements.threshold.value = '35';
    h.elements.threshold.oninput();
    await until(() => h.elements.lifecycle.textContent === 'READY');
    h.elements.record.onclick();
    assert.equal(h.elements.lifecycle.textContent, 'RECORDING');
    let resolveProcess;
    h.process(() => new Promise(resolve => { resolveProcess = resolve; }));
    await until(() => resolveProcess);
    const generation = h.get('generation');
    h.elements.sideTab.onclick();
    assert.equal(h.elements.lifecycle.textContent, 'VIEW_SELECTED');
    assert.equal(h.elements.viewBadge.textContent, 'SIDE');
    assert.equal(h.elements.frontModel.hidden, true);
    assert.equal(h.elements.frontTrials.hidden, true);
    assert.equal(h.elements.sidePlaceholder.hidden, false);
    assert.equal(h.elements.threshold.value, '25');
    assert.match(h.elements.recstatus.textContent, /discarded/);
    assert.equal(h.get('rec'), null);
    assert.equal(h.get('background'), false);
    assert.equal(h.get('scale'), null);
    assert.equal(h.get('roi'), null);
    assert.ok(h.get('generation') > generation);
    resolveProcess({pixels: 50000, clipped: false, overlay: 'stale'});
    await wait(10);
    assert.notEqual(h.elements.mask.src, 'stale');
    assert.equal(h.get('history.length'), 0);
    const calls = h.processCalls;
    await h.elements.bg.onclick();
    calibrate(h);
    assert.equal(h.elements.lifecycle.textContent, 'CALIBRATED');
    await wait(10);
    assert.equal(h.processCalls, calls);
    const sideId = h.get('viewSetups.SIDE.id');
    h.elements.frontTab.onclick();
    assert.equal(h.elements.lifecycle.textContent, 'VIEW_SELECTED');
    assert.equal(h.get('scale'), null);
    assert.equal(h.elements.threshold.value, '35');
    assert.notEqual(h.get('viewSetups.FRONT.id'), sideId);
  } finally { h.stop(); }
});

test('a valid FRONT recording reaches REVIEW and retains frame pixels', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    await h.elements.bg.onclick();
    calibrate(h);
    await until(() => h.elements.lifecycle.textContent === 'READY');
    h.elements.record.onclick();
    vm.runInContext("rec.samples = Array.from({length: 10}, (_, i) => ({t: 3*i, a: 0.25, pixels: 10000})); finish(true)", h.ctx);
    assert.equal(h.elements.lifecycle.textContent, 'REVIEW');
    assert.equal(h.get('runs.length'), 1);
    assert.equal(h.get('frames.length'), 10);
    assert.equal(h.get('frames[0].pixels'), 10000);
  } finally { h.stop(); }
});

test('pending background cannot overwrite a new setup and disconnect resets camera', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    let resolveBackground;
    h.background(() => new Promise(resolve => { resolveBackground = resolve; }));
    const pending = h.elements.bg.onclick();
    await until(() => resolveBackground);
    h.elements.sideTab.onclick();
    assert.equal(h.elements.bg.disabled, true);
    resolveBackground({ok: true});
    await pending;
    assert.equal(h.get('background'), false);
    assert.equal(h.elements.lifecycle.textContent, 'VIEW_SELECTED');
    h.track.onended();
    assert.equal(h.elements.lifecycle.textContent, 'NO_CAMERA');
    assert.equal(h.get('stream'), null);
    assert.equal(h.get('scale'), null);
  } finally { h.stop(); }
});

test('resolution changes and configuration edits invalidate current measurements', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    await h.elements.bg.onclick();
    calibrate(h);
    await until(() => h.elements.lifecycle.textContent === 'READY');
    const generation = h.get('generation');
    h.elements.threshold.oninput();
    assert.ok(h.get('generation') > generation);
    assert.equal(h.get('history.length'), 0);
    h.elements.cal.onclick();
    h.elements.view.onclick({clientX: 100, clientY: 100});
    h.elements.length.value = '0.6';
    h.elements.length.onchange();
    h.elements.view.onclick({clientX: 200, clientY: 100});
    assert.equal(h.get('scale'), null);
    assert.equal(h.get('mode'), null);
    h.elements.video.videoWidth = 1280;
    h.elements.video.onresize();
    assert.equal(h.elements.lifecycle.textContent, 'NO_CAMERA');
    assert.equal(h.get('background'), false);
    assert.equal(h.get('scale'), null);
  } finally { h.stop(); }
});

test('camera crop setting changes reset setup even while a process request is pending', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    let resolveProcess;
    h.process(() => new Promise(resolve => { resolveProcess = resolve; }));
    await h.elements.bg.onclick();
    await until(() => resolveProcess);
    h.track.settings.resizeMode = 'crop-and-scale';
    await until(() => h.elements.lifecycle.textContent === 'NO_CAMERA');
    resolveProcess({pixels: 10000, clipped: false, overlay: 'stale'});
    await wait(5);
    assert.notEqual(h.elements.mask.src, 'stale');
    assert.equal(h.get('background'), false);
  } finally { h.stop(); }
});

test('SIDE freeze displays mapped source only and refreeze replaces its generation', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    h.elements.sideTab.onclick();
    assert.equal(h.elements.freezeSide.disabled, true);
    await h.elements.bg.onclick();
    calibrate(h);
    assert.equal(h.elements.freezeSide.disabled, false);
    const calls = h.processCalls;
    await h.elements.freezeSide.onclick();
    const source = h.get('sideSource.source_id');
    const generation = h.get('generation');
    const setupId = h.get('sideSource.setup_id');
    const calibrationId = h.get('sideSource.calibration_id');
    assert.equal(h.elements.sideGrid.src, 'grid');
    assert.equal(h.elements.mask.src, 'side-overlay');
    assert.match(h.elements.sideSource.textContent, /Frozen source SIDE-/);
    assert.match(h.elements.sideDiagnostics.textContent, /square cells/);
    assert.equal(h.elements.frontModel.hidden, true);
    assert.equal(h.get('last'), null);
    h.elements.view.onclick({clientX:100,clientY:100});
    h.elements.view.onclick({clientX:200,clientY:200});
    assert.equal(h.get('roi'), null);
    assert.equal(h.get('generation'), generation);
    assert.equal(h.processCalls, calls);
    assert.equal(h.elements.freezeSide.disabled, false);
    await h.elements.freezeSide.onclick();
    assert.notEqual(h.get('sideSource.source_id'), source);
    assert.ok(h.get('generation') > generation);
    assert.equal(h.get('sideSource.setup_id'), setupId);
    assert.equal(h.get('sideSource.calibration_id'), calibrationId);
    h.elements.facing.value = 'RIGHT';
    h.elements.facing.onchange();
    assert.equal(h.get('sideSource'), null);
    assert.equal(h.elements.sideGrid.src, undefined);
    assert.equal(h.elements.mask.src, undefined);
    assert.equal(h.get('mode'), null);
  } finally { h.stop(); }
});

test('pending SIDE mapping never crosses changed settings or view generations', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    h.elements.sideTab.onclick();
    await h.elements.bg.onclick();
    calibrate(h);
    let resolveSide, payload;
    h.side(p => { payload=p; return new Promise(resolve => {resolveSide=resolve;}); });
    const pending = h.elements.freezeSide.onclick();
    await until(() => resolveSide);
    assert.equal(h.elements.freezeSide.disabled, true);
    h.elements.threshold.oninput();
    assert.equal(h.get('sideSource'), null);
    resolveSide({...payload, grid_preview:'stale-grid', source_overlay:'stale-overlay'});
    await pending;
    assert.notEqual(h.elements.sideGrid.src, 'stale-grid');
    assert.notEqual(h.elements.mask.src, 'stale-overlay');
    resolveSide=null;
    const next=h.elements.freezeSide.onclick();
    await until(() => resolveSide);
    h.elements.frontTab.onclick();
    resolveSide({...payload, grid_preview:'stale-grid', source_overlay:'stale-overlay'});
    await next;
    assert.equal(h.get('sideSource'), null);
    assert.equal(h.elements.sideGrid.src, undefined);
    assert.equal(h.get('backgroundIdentity'), null);
  } finally { h.stop(); }
});

test('SIDE mapping failure or mismatched identity cannot display a valid preview', async () => {
  const h = harness();
  try {
    await h.elements.start.onclick();
    h.elements.sideTab.onclick();
    await h.elements.bg.onclick();
    calibrate(h);
    h.side(async () => { throw Error('Clipped SIDE mask'); });
    await h.elements.freezeSide.onclick();
    assert.match(h.elements.status.textContent, /Clipped/);
    assert.equal(h.get('sideSource'), null);
    assert.equal(h.get('mode'), null);
    h.side(async p => ({...p, generation:p.generation-1, grid_preview:'wrong'}));
    await h.elements.freezeSide.onclick();
    assert.match(h.elements.status.textContent, /identity mismatch/);
    assert.equal(h.elements.sideGrid.src, undefined);
    assert.equal(h.get('sideSource'), null);
  } finally { h.stop(); }
});
