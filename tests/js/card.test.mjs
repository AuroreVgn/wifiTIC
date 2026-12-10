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
  return {context, Card: elements['wifitic-energy-card']};
}

const {context, Card} = loadCard();
const gaugeScale = vm.runInContext('gaugeScale', context);

const ESTIMATED = 'sensor.wifitic_puissance_soutiree_du_reseau_estimee';
const SUBSCRIBED = 'sensor.wifitic_puissance_souscrite_au_contrat';

/** Markup of the import gauge tile for the given states and card config. */
function importGauge({watts, subscribedKva, config = {}}) {
  const states = {[ESTIMATED]: {state: String(watts), attributes: {}}};
  if (subscribedKva !== undefined) states[SUBSCRIBED] = {state: String(subscribedKva), attributes: {}};
  const card = new Card();
  card._hass = {states};
  card.setConfig({power_display: 'gauges', show_graph: false, ...config});
  const markup = card.shadowRoot.innerHTML;
  const start = markup.indexOf('<div class="tile gauge-tile import');
  return markup.slice(start, markup.indexOf('<div class="tile gauge-tile export'));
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

// ------------------------------------------------------------------ gauge

test('a tick marks the subscription, followed by the tolerated and cut zones', () => {
  const tile = importGauge({watts: 5000, subscribedKva: 9});
  assert.match(tile, /class="limit-tick"/);
  assert.match(tile, /tolerated-zone/);
  assert.match(tile, /cut-zone/);
  assert.doesNotMatch(tile, /gauge-tile import over/);
  assert.match(plain(tile), /Souscrit : 9 kVA</);
  assert.match(plain(tile), /gauge-reading">5 000 W/);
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

// --------------------------------------------------------------- explicit

test('an explicit maximum keeps the old gauge, without tick or zones', () => {
  const tile = importGauge({watts: 5000, subscribedKva: 9, config: {power_gauge_max_import: 7000}});
  assert.doesNotMatch(tile, /limit-tick|limit-zone/);
  assert.doesNotMatch(tile, /gauge-tile import over/);
  assert.match(plain(tile), /Max\. 7 000 W/);
});
