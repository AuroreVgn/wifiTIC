// Tests for how the bundled Lovelace card finds tariff index sensors, with
// Node's built-in runner: node --test 'tests/js/*.test.mjs'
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
  return {Card: elements['wifitic-energy-card'], Editor: elements['wifitic-energy-card-editor']};
}

const {Card, Editor} = loadCard();

function card(states, config = {}) {
  const result = new Card();
  result._hass = {states};
  result.setConfig({show_graph: false, ...config});
  return result;
}

const index = (number, name, kwh) => ({
  state: String(kwh * 1000),
  attributes: {friendly_name: `WiFiTIC Index énergie soutirée – ${name}`, tariff_index: number},
});

/** Rows of the "Index tarifaires" section. */
function indexRows(markup) {
  const start = markup.indexOf('Index tarifaires');
  const section = markup.slice(start, markup.indexOf('</section>', start));
  return [...section.matchAll(/<span>([^<]*)<\/span><strong>([^<]*)<\/strong>/g)]
    .map(([, label, value]) => [label, value.replace(/\s/g, ' ')]);
}

test('a Base contract shows its single index', () => {
  const view = card({'sensor.wifitic_index_energie_soutiree_toutes_heures': index(1, 'Toutes heures', 43706.93)});
  assert.deepEqual(indexRows(view.shadowRoot.innerHTML), [['Toutes heures', '43 706,93 kWh']]);
});

test('renamed entities are found by their index number', () => {
  const view = card({
    'sensor.entree_rdc_wifitic_index_hc': index(1, 'Heures creuses', 1000),
    'sensor.entree_rdc_wifitic_index_hp': index(2, 'Heures pleines', 2000),
  });
  assert.equal(view.entity('index_1'), 'sensor.entree_rdc_wifitic_index_hc');
  assert.equal(view.entity('index_2'), 'sensor.entree_rdc_wifitic_index_hp');
  assert.deepEqual(indexRows(view.shadowRoot.innerHTML).map(([label]) => label), ['Heures creuses', 'Heures pleines']);
});

test('indexes beyond the sixth are shown', () => {
  const states = Object.fromEntries(Array.from({length: 10}, (_, i) =>
    [`sensor.wifitic_index_${i + 1}`, index(i + 1, `Période ${i + 1}`, i + 1)]));
  assert.equal(indexRows(card(states).shadowRoot.innerHTML).length, 10);
});

test('an entity chosen in the card configuration still wins', () => {
  const view = card(
    {'sensor.wifitic_index_toutes_heures': index(1, 'Toutes heures', 1), 'sensor.my_index': {state: '5', attributes: {}}},
    {index_1: 'sensor.my_index'},
  );
  assert.equal(view.entity('index_1'), 'sensor.my_index');
});

test('two meters with the same index number fall back to the name lookup', () => {
  const view = card({
    'sensor.wifitic_a_index_1': index(1, 'Toutes heures', 1),
    'sensor.wifitic_b_index_1': index(1, 'Toutes heures', 2),
  });
  assert.ok(!['sensor.wifitic_a_index_1', 'sensor.wifitic_b_index_1'].includes(view.entity('index_1')));
});

test('sensors from an older integration version, without the number, are still found by name', () => {
  const id = 'sensor.wifitic_index_energie_soutiree_heures_creuses_jour_normal';
  const view = card({[id]: {state: '1000', attributes: {friendly_name: 'WiFiTIC Index énergie soutirée – Heures creuses jour normal'}}});
  assert.equal(view.entity('index_1'), id);
});

test('the editor shows the index sensor the card uses', () => {
  const states = {'sensor.entree_rdc_wifitic_index_toutes_heures': index(1, 'Toutes heures', 1)};
  const editor = new Editor();
  editor._hass = {states};
  assert.equal(editor.findDefaultEntity('index_1'), card(states).entity('index_1'));
  assert.equal(editor.findDefaultEntity('index_1'), 'sensor.entree_rdc_wifitic_index_toutes_heures');
});

test('the editor leaves a field empty when the card finds nothing', () => {
  const editor = new Editor();
  editor._hass = {states: {}};
  assert.equal(editor.findDefaultEntity('index_2'), '');
});
