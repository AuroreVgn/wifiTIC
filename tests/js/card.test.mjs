// Tests for the bundled Lovelace card, with Node's built-in runner:
//   node --test tests/js/
// The card is loaded in a VM context with just enough DOM stubs to build its
// markup; no browser and no dependencies.
import assert from 'node:assert/strict';
import fs from 'node:fs';
import test from 'node:test';
import vm from 'node:vm';

const CARD = new URL('../../custom_components/wifitic/www/wifitic-energy-card.js', import.meta.url);

function loadCard() {
  const elements = {};
  class HTMLElement {
    attachShadow() {
      this.shadowRoot = {innerHTML: '', querySelector: () => null, querySelectorAll: () => []};
      return this.shadowRoot;
    }
  }
  const context = vm.createContext({
    HTMLElement,
    customElements: {define: (name, cls) => { elements[name] = cls; }},
    window: {},
    document: {createElement: () => ({})},
    CustomEvent: class {},
    queueMicrotask,
    console,
  });
  vm.runInContext(fs.readFileSync(CARD, 'utf8'), context);
  return {context, Card: elements['wifitic-energy-card'], Editor: elements['wifitic-energy-card-editor']};
}

const {context, Card, Editor} = loadCard();
const gaugeScale = vm.runInContext('gaugeScale', context);

const ESTIMATED = 'sensor.wifitic_puissance_soutiree_du_reseau_estimee';
const SUBSCRIBED = 'sensor.wifitic_puissance_souscrite_au_contrat';
const USAGE = 'sensor.wifitic_utilisation_de_la_puissance_souscrite';

/** Markup of the import gauge tile for the given states and card config. */
function importGauge({watts, subscribedKva, usage, phase, phases, config = {}}) {
  const states = {[ESTIMATED]: {state: String(watts), attributes: {}}};
  if (subscribedKva !== undefined) states[SUBSCRIBED] = {state: String(subscribedKva), attributes: {}};
  if (usage !== undefined) states[USAGE] = {state: String(usage), attributes: {phase, phases_usage: phases}};
  const card = new Card();
  card._hass = {states};
  card.setConfig({power_display: 'gauges', show_graph: false, ...config});
  const markup = card.shadowRoot.innerHTML;
  const start = markup.indexOf('<div class="tile gauge-tile import');
  return markup.slice(start, markup.indexOf('<div class="tile gauge-tile export'));
}

function exportGauge({watts, config = {}}) {
  const card = new Card();
  card._hass = {states: {'sensor.wifitic_puissance_injectee_sur_le_reseau': {state: String(watts), attributes: {}}}};
  card.setConfig({power_display: 'gauges', show_graph: false, ...config});
  const markup = card.shadowRoot.innerHTML;
  const start = markup.indexOf('<div class="tile gauge-tile export');
  return markup.slice(start, markup.indexOf('</div></div>', start) + 12);
}

const plain = (text) => text.replace(/\s/g, ' ');  // fr-FR uses narrow no-break spaces

// ------------------------------------------------------------------ scale

test('subscription sets the import scale up to 150 %', () => {
  // 9 kVA -> 8 550 W of estimated power (x 0.95); arc up to 12 825 W.
  const {max, limit} = gaugeScale({subscribedKva: 9, kind: 'import'});
  assert.equal(Math.round(limit), 8550);
  assert.equal(Math.round(max), 12825);
});

test('an explicit maximum wins over the subscription', () => {
  assert.deepEqual({...gaugeScale({configured: 7000, subscribedKva: 9, kind: 'import'})}, {max: 7000, limit: null});
  assert.deepEqual({...gaugeScale({legacy: 7000, subscribedKva: 9, kind: 'import'})}, {max: 7000, limit: null});
});

test('the old stub default of 6000 counts as not set', () => {
  assert.equal(Math.round(gaugeScale({legacy: 6000, subscribedKva: 9, kind: 'import'}).limit), 8550);
});

test('without a subscription, or for export, 6000 W as before', () => {
  assert.deepEqual({...gaugeScale({kind: 'import'})}, {max: 6000, limit: null});
  assert.deepEqual({...gaugeScale({subscribedKva: 9, kind: 'export'})}, {max: 6000, limit: null});
});

// ----------------------------------------------------- single-phase gauge

test('the gauge uses one continuous horizontal gradient across the full arc', () => {
  const tile = importGauge({watts: 5000, subscribedKva: 9});
  assert.match(tile, /<linearGradient id="gauge-gradient-import" color-interpolation="sRGB" gradientUnits="userSpaceOnUse" x1="20\.16" y1="83\.00" x2="99\.84" y2="83\.00">/);
  assert.match(tile, /<stop offset="0%" stop-color="#35c46a"\/><stop offset="50%" stop-color="#e0c52f"\/><stop offset="100%" stop-color="#8b0000"\/>/);
  assert.match(tile, /<path d="M 20\.16 83\.00 A 46 46 0 1 1 99\.84 83\.00" fill="none" stroke="url\(#gauge-gradient-import\)" stroke-width="9" stroke-linecap="round"\/>/);
  assert.doesNotMatch(tile, /gauge-gradient" stroke=/);
});

test('the export gauge uses a yellow gradient from start to end', () => {
  const tile = exportGauge({watts: 2500});
  assert.match(tile, /<stop offset="0%" stop-color="#fff7ad"\/><stop offset="50%" stop-color="#ffdf32"\/><stop offset="100%" stop-color="#f2b900"\/>/);
});

test('automatic subscription scale keeps the gradient clear and marks 100 %', () => {
  const tile = importGauge({watts: 5000, subscribedKva: 9});
  assert.match(tile, /class="limit-tick"/);
  assert.doesNotMatch(tile, /tolerated-zone|cut-zone|class="limit-zone"/);
  assert.match(tile, /stroke="url\\(#gauge-gradient-import\\)"/);
  assert.doesNotMatch(tile, /gauge-tile import over/);
  assert.match(plain(tile), /Souscrit : 9 kVA</);
  assert.match(plain(tile), /class="gauge-number">5 000</);
  assert.doesNotMatch(tile, /gauge-reading/);
});

test('up to 130 %, the overload is shown as tolerated', () => {
  // 9 000 W against 8 550 W: about 5 % over, which the meter tolerates.
  const tile = importGauge({watts: 9000, subscribedKva: 9});
  assert.match(tile, /gauge-tile import over tolerated/);
  assert.match(plain(tile), /Dépassement : \+5 % · toléré/);
  assert.match(tile, /aria-valuenow="9000"/);
});

test('above 130 %, the gauge warns that the meter may cut', () => {
  // 12 000 W against 8 550 W: about 40 % over.
  const tile = importGauge({watts: 12000, subscribedKva: 9});
  assert.match(tile, /gauge-tile import over cut/);
  assert.match(plain(tile), /Dépassement : \+40 % · coupure possible/);
});

// ------------------------------------------------------ three-phase gauge

test('three-phase: the most loaded phase is shown against its third', () => {
  const tile = importGauge({watts: 5000, subscribedKva: 9, usage: 60, phase: 3});
  assert.doesNotMatch(tile, /gauge-tile import over/);
  assert.match(plain(tile), /Souscrit : 9 kVA · 3 kVA par phase</);
});

test('three-phase: one overloaded phase warns while the total is low', () => {
  // 4 000 W in total is well under the 9 kVA tick, but L3 is at 117 % of 3 kVA.
  const tile = importGauge({watts: 4000, subscribedKva: 9, usage: 116.7, phase: 3});
  assert.match(tile, /gauge-tile import over tolerated/);
  assert.match(plain(tile), /Phase 3 : \+17 % · toléré/);
});

test('three-phase: a phase past 130 % may cut', () => {
  const tile = importGauge({watts: 4500, subscribedKva: 9, usage: 140, phase: 1});
  assert.match(tile, /gauge-tile import over cut/);
  assert.match(plain(tile), /Phase 1 : \+40 % · coupure possible/);
});


test('three-phase automatic scale keeps the same clear gradient and all three phase rings', () => {
  const tile = importGauge({watts: 4000, subscribedKva: 9, usage: 116.7, phase: 3, phases: [13.5, 18.7, 116.7]});
  assert.match(tile, /stroke="url\\(#gauge-gradient-import\\)"/);
  assert.match(tile, /class="limit-tick"/);
  assert.doesNotMatch(tile, /tolerated-zone|cut-zone|class="limit-zone"/);
  for (const n of [1, 2, 3]) assert.match(tile, new RegExp(`<g class="phase-${n}" data-usage="`));
  assert.equal([...tile.matchAll(/class="phase-ring /g)].length, 3);
  assert.match(plain(tile), /Phase 3 : \\+17 % · toléré/);
});

test('three-phase: one ring per phase, coloured by its zone', () => {
  const tile = importGauge({watts: 4000, subscribedKva: 9, usage: 116.7, phase: 3, phases: [13.5, 18.7, 116.7]});
  for (const [n, usage, zone] of [[1, 13.5, 'normal'], [2, 18.7, 'normal'], [3, 116.7, 'tolerated']]) {
    const ring = tile.match(new RegExp(`<g class="phase-${n}" data-usage="${usage}">.*?</g>`))?.[0];
    assert.ok(ring, `ring ${n}`);
    assert.match(ring, new RegExp(`phase-ring ${zone}-ring`));
    assert.match(ring, new RegExp(`class="phase-number"[^>]*>${n}</text>`));
  }
  assert.match(tile, /class="phase-tick"/);
  assert.match(tile, /gauge-number with-rings/);
});

test('three-phase: the rings share the arc scale, tick at 100 %', () => {
  // A phase at 100 % of its third ends exactly on the tick; at 150 %, at the end.
  const tile = importGauge({watts: 4000, subscribedKva: 9, usage: 150, phase: 2, phases: [0, 150, 100]});
  assert.match(tile, /<g class="phase-1" data-usage="0">(?:(?!phase-ring).)*<\/g>/);  // nothing to fill
  assert.match(tile, /phase-2[^]*?cut-ring/);
  // The tick line and phase 3's ring end lie on the same angle.
  const tick = tile.match(/class="phase-tick" x1="([\d.]+)" y1="([\d.]+)" x2="([\d.]+)" y2="([\d.]+)"/).slice(1).map(Number);
  const ring3 = tile.match(/<g class="phase-3"[^>]*><path[^>]*><path class="phase-ring[^"]*" d="[^"]* ([\d.]+) ([\d.]+)"/).slice(1).map(Number);
  const angle = (x, y) => Math.atan2(y - 60, x - 60);
  assert.ok(Math.abs(angle(tick[2], tick[3]) - angle(...ring3)) < 0.01);
});

test('single-phase: no rings', () => {
  assert.doesNotMatch(importGauge({watts: 5000, subscribedKva: 9}), /phase-ring|phase-track|with-rings/);
});

// --------------------------------------------------------------- explicit

test('an explicit maximum keeps the old gauge, without tick or zones', () => {
  const tile = importGauge({watts: 5000, subscribedKva: 9, usage: 140, phase: 1, config: {power_gauge_max_import: 7000}});
  assert.doesNotMatch(tile, /limit-tick|limit-zone/);
  assert.doesNotMatch(tile, /gauge-tile import over/);
  assert.match(plain(tile), /Max\. 7 000 W/);
});

// ------------------------------------------------------- measured power

const MEASURED = 'sensor.wifitic_puissance_soutiree_du_reseau_mesuree';
const APPARENT = 'sensor.wifitic_puissance_apparente';
const FACTOR = 'sensor.wifitic_facteur_de_puissance';

function renderCard(values, config = {}) {
  const states = Object.fromEntries(Object.entries(values).map(([id, v]) => [id, {state: String(v), attributes: {}}]));
  const card = new Card();
  card._hass = {states};
  card.setConfig({show_graph: false, ...config});
  return plain(card.shadowRoot.innerHTML);
}

test('the measured power is shown when available, its source once in the footer', () => {
  const markup = renderCard({[ESTIMATED]: 1473, [MEASURED]: 1080, [APPARENT]: 1551, [FACTOR]: 0.7});
  assert.match(markup, /class="value">1 080 W/);
  assert.match(markup, /Soutirage en W mesuré par la progression de l’index d’énergie sur 2 minutes \(facteur de puissance : 0,7\)/);
  assert.doesNotMatch(markup, /Coefficient/);
});

test('without the measured power, the estimate and its coefficient in the footer', () => {
  const markup = renderCard({[ESTIMATED]: 1473, [APPARENT]: 1551});
  assert.match(markup, /class="value">1 473 W/);
  assert.match(markup, /calculé à partir des VA \(coefficient indicatif : 0,95\)/);
  assert.doesNotMatch(markup, /Coefficient/);  // not repeated in the tiles
});

test('the needle and zones follow apparent power, whatever the W shown', () => {
  // 7 000 W measured is well under 9 kVA, but 9 450 VA is 5 % over it.
  const markup = renderCard({[ESTIMATED]: 8978, [MEASURED]: 7000, [APPARENT]: 9450, [SUBSCRIBED]: 9}, {power_display: 'gauges'});
  assert.match(markup, /gauge-tile import over tolerated/);
  assert.match(markup, /Dépassement : \+5 % · toléré/);
  assert.match(markup, /class="gauge-number">7 000</);
});

// ------------------------------------------------------------ tiles mode

test('tiles: the subscription usage under the value', () => {
  const markup = renderCard({[ESTIMATED]: 4000, [APPARENT]: 4210, [SUBSCRIBED]: 9});
  assert.match(markup, /usage-line">Souscrit : 9 kVA · 47 %</);
  assert.doesNotMatch(markup, /tile import over/);
});

test('tiles: an overload colours the value and says how far over', () => {
  const tolerated = renderCard({[ESTIMATED]: 8978, [APPARENT]: 9450, [SUBSCRIBED]: 9});
  assert.match(tolerated, /tile import over tolerated/);
  assert.match(tolerated, /usage-line">Dépassement : \+5 % · toléré</);
  const cut = renderCard({[ESTIMATED]: 12000, [APPARENT]: 12632, [SUBSCRIBED]: 9});
  assert.match(cut, /tile import over cut/);
  assert.match(cut, /coupure possible/);
});

test('tiles, three-phase: each phase against its third, overload from the worst', () => {
  const states = (usage, phases) => {
    const card = new Card();
    card._hass = {states: {
      [ESTIMATED]: {state: '4000', attributes: {}}, [APPARENT]: {state: '4210', attributes: {}},
      [SUBSCRIBED]: {state: '9', attributes: {}},
      'sensor.wifitic_utilisation_de_la_puissance_souscrite': {state: String(usage), attributes: {phase: 3, phases_usage: phases}},
    }};
    card.setConfig({show_graph: false});
    return plain(card.shadowRoot.innerHTML);
  };
  assert.match(states(19.5, [13.5, 18.7, 19.5]), /usage-line">Phases : 14 · 19 · 20 % de 3 kVA</);
  const over = states(116.7, [13.5, 18.7, 116.7]);
  assert.match(over, /tile import over tolerated/);
  assert.match(over, /usage-line">Phase 3 : \+17 % · toléré</);
});

test('tiles: nothing new without a subscription', () => {
  assert.doesNotMatch(renderCard({[ESTIMATED]: 4000, [APPARENT]: 4210}), /class="usage-line"/);
});

test('disabled supplier entities are omitted from diagnostics', () => {
  const card = new Card();
  card._hass = {states: {
    'sensor.wifitic_profil_tarifaire_fournisseur_aujourdhui': {state: 'HC', attributes: {}},
    'sensor.wifitic_profil_tarifaire_fournisseur_demain': {state: 'HP', attributes: {}},
    'sensor.wifitic_contrat_electrique': {state: 'Zen Flex', attributes: {}},
  }};
  card.setConfig({
    show_graph: false,
    disabled_entities: ['supplier_today', 'supplier_tomorrow'],
  });
  const markup = plain(card.shadowRoot.innerHTML);
  assert.doesNotMatch(markup, /Période fournisseur actuelle/);
  assert.doesNotMatch(markup, /Période fournisseur demain/);
  assert.match(markup, /Contrat/);
});

test('disabled tariff period and indexes do not leave empty display sections', () => {
  const card = new Card();
  card._hass = {states: {
    'sensor.wifitic_periode_tarifaire': {state: 'Heures pleines', attributes: {}},
    'sensor.wifitic_index_energie_soutiree_heures_creuses_jour_normal': {
      state: '1234', attributes: {tariff_index: 1, friendly_name: 'Index heures creuses'},
    },
  }};
  card.setConfig({show_graph: false, disabled_entities: ['tariff_period', 'index_1']});
  const markup = plain(card.shadowRoot.innerHTML);
  assert.doesNotMatch(markup, /class="pill"/);
  assert.doesNotMatch(markup, /Index tarifaires/);
});

// ---------------------------------------------------------- entity lookup

test('lookup by name: the total wins over the per-phase sensors', () => {
  // Entity IDs that are not the defaults (device renamed), so the card
  // searches by name, with the per-phase sensors enabled.
  const named = (id, name, state) => [id, {state, attributes: {friendly_name: name}}];
  const states = Object.fromEntries([
    named('sensor.wifitic_58efbc_puissance_apparente_soutiree', 'WiFiTIC 58efbc Puissance apparente soutirée', '1551'),
    ...[1, 2, 3].map(n => named(`sensor.wifitic_58efbc_puissance_apparente_phase_${n}`, `WiFiTIC 58efbc Puissance apparente phase ${n}`, '500')),
  ]);
  const card = new Card();
  card._hass = {states};
  card.setConfig({});
  assert.equal(card.entity('apparent_power'), 'sensor.wifitic_58efbc_puissance_apparente_soutiree');
  assert.equal(plain(card.fmt('apparent_power', 'VA')), '1 551 VA');
});

test('lookup by name: the editor shows the same total as the card', () => {
  const named = (id, name) => [id, {state: '500', attributes: {friendly_name: name}}];
  const states = Object.fromEntries([
    named('sensor.wifitic_58efbc_puissance_apparente_soutiree', 'WiFiTIC 58efbc Puissance apparente soutirée'),
    ...[1, 2, 3].map(n => named(`sensor.wifitic_58efbc_puissance_apparente_phase_${n}`, `WiFiTIC 58efbc Puissance apparente phase ${n}`)),
  ]);
  const editor = new Editor();
  editor._hass = {states};
  assert.equal(editor.findDefaultEntity('apparent_power'), 'sensor.wifitic_58efbc_puissance_apparente_soutiree');
});

test('lookup by name: an alias still works when the full name is not found', () => {
  const states = {'sensor.wifitic_apparente': {state: '700', attributes: {friendly_name: 'WiFiTIC Puissance apparente'}}};
  const card = new Card();
  card._hass = {states};
  card.setConfig({});
  assert.equal(card.entity('apparent_power'), 'sensor.wifitic_apparente');
});

// ---------------------------------------------------------------- graph

const graphScale = vm.runInContext('graphScale', context);

test('graph scale: round steps, at most 4, top on a whole step', () => {
  for (const [max, step, top] of [[0, 50, 100], [450, 200, 600], [1080, 500, 1500], [2600, 1000, 3000], [9000, 5000, 10000]]) {
    assert.deepEqual({...graphScale(max)}, {step, top}, `max ${max}`);
  }
});

test('graph: value labels on the grid lines, and the time span', () => {
  const card = new Card();
  const t0 = Date.now() - 30 * 60000;
  card._history = [{t: t0, imp: 400, exp: 0}, {t: t0 + 15 * 60000, imp: 2600, exp: 0}, {t: t0 + 30 * 60000, imp: 900, exp: 0}];
  card._hass = {states: {}};
  card.setConfig({mode: 'detailed', show_graph: true});
  const markup = plain(card.shadowRoot.innerHTML);
  const labels = [...markup.matchAll(/class="axis-y"[^>]*>([^<]*)</g)].map(m => m[1]);
  assert.deepEqual(labels, ['0 W', '1 kW', '2 kW', '3 kW']);
  assert.equal([...markup.matchAll(/class="grid-line"/g)].length, 4);
  const time = t => new Date(t).toLocaleTimeString('fr-FR', {hour: '2-digit', minute: '2-digit'});
  assert.match(markup, new RegExp(`class="axis-x"><span>${time(t0)}</span><span>${time(t0 + 30 * 60000)}</span>`));
});
