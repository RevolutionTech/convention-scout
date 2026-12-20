// Runs a page's script against a minimal fake DOM and prints the HTML it wrote, by element id.
// usage: node page_harness.js <page.html> <json served for every fetch>
const fs = require("fs");
const [, , pagePath, dataPath] = process.argv;
const script = fs.readFileSync(pagePath, "utf8").match(/<script>\n([\s\S]*?)<\/script>/)[1];
const served = JSON.parse(fs.readFileSync(dataPath, "utf8"));

class FakeElement {
  constructor() { Object.assign(this, { children: [], innerHTML: "", textContent: "", value: "", checked: false, hidden: false, dataset: {}, className: "", attrs: {}, style: { setProperty() {} }, classList: { add() {}, remove() {} } }); }
  addEventListener() {}
  appendChild(child) { this.children.push(child); }
  insertAdjacentHTML(_, html) { this.innerHTML += html; }
  setAttribute(name, value) { this.attrs[name] = value; }
  getAttribute(name) { return this.attrs[name] ?? null; }
  querySelectorAll() { return []; }
  closest() { return null; }
  observe() {}
  get offsetHeight() { return 0; }
}
const elements = {};
const bodyClasses = [];
global.document = {
  getElementById: (id) => (elements[id] ||= new FakeElement()),
  createElement: () => new FakeElement(),
  querySelectorAll: () => [],
  body: Object.assign(new FakeElement(), { classList: { add: (name) => bodyClasses.push(name) } }),
  documentElement: new FakeElement(),
};
global.window = { matchMedia: () => ({ matches: false }), scrollTo() {} };
global.localStorage = { getItem: () => null, setItem() {} };
global.fetch = async () => ({ ok: true, json: async () => served });
global.ResizeObserver = class { observe() {} };
global.getComputedStyle = () => ({ getPropertyValue: () => "" });
global.CSS = { escape: (text) => text };

new Function(script)();
setTimeout(() => {
  const html = Object.fromEntries(Object.entries(elements).map(([id, el]) => [id, el.innerHTML]));
  console.log(JSON.stringify({ html, bodyClasses, pinCount: (elements["map-canvas"] || { children: [] }).children.length }));
}, 50);
