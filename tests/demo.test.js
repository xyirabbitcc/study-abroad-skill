// Offline behavior tests. Run with node --test tests/demo.test.js.
const test = require("node:test");
const assert = require("node:assert/strict");
const fs = require("node:fs");
const path = require("node:path");
const vm = require("node:vm");

const read = file => fs.readFileSync(path.join(__dirname, "../docs", file), "utf8");
const html = read("index.html");
const script = read("prompts.js") + "\n" + read("app.js");

function element() {
  return {
    dataset: {}, value: "", textContent: "", hidden: false, children: [],
    classList: {toggle() {}},
    setAttribute(k, v) { this[k] = v; },
    addEventListener(k, fn) { this[k] = fn; },
    appendChild(node) { this.children.push(node); },
    replaceChildren() { this.children = []; },
    focus() {}, scrollIntoView() {}
  };
}

// A small stand-in for the page controls, independent of browser APIs and layout.
function demo(route) {
  const ui = Object.fromEntries([...html.matchAll(/\bid="([^"]+)"/g)].map(m => [m[1],element()]));
  const controls = [...html.matchAll(/<button data-case="(\d+)"/g)].map(m => ({
    ...element(), dataset: {case:m[1]}
  }));
  ui.language.textContent = "English";
  ui.language.dataset.en = "中文";
  ui.repoLink.href = "https://github.com/xyirabbitcc/study-abroad-skill";
  ui.draft.placeholder = "粘贴脱敏文本…";
  ui.draft.dataset.placeholder = "Paste a redacted excerpt…";
  ui.select.options = [];
  ui.select.add = option => ui.select.options.push(option);
  Object.defineProperty(ui.select, "selectedIndex", {
    get() { return this.options.findIndex(o => o.value === this.value); }
  });
  const document = {
    documentElement: {}, title: "Study Abroad Skill",
    getElementById(id) { assert.ok(ui[id], "Missing page element " + id); return ui[id]; },
    querySelectorAll(selector) {
      if (selector === "[data-case]") return controls;
      if (selector === "[data-en]") return [ui.language];
      if (selector === "#picks button") return ui.picks.children;
      throw Error("Unexpected selector " + selector);
    },
    createElement: element
  };
  const base = "https://xyirabbitcc.github.io/study-abroad-skill/";
  const location = new URL(route, base);
  const window = {addEventListener(k, f) { this[k] = f; }};
  let copied;
  const sandbox = {
    document, location, window, URL, URLSearchParams,
    Option: function(text, value) { this.textContent = text; this.value = value; },
    history: {replaceState(a,b,url) { location.href = new URL(url,location.href).href; }},
    navigator: {clipboard:{async writeText(value) { copied = value; }}}
  };
  vm.runInNewContext(script, sandbox);
  window.load();
  return {ui, controls, document, location, copied: () => copied};
}

test("Switch languages without losing a draft, selected prompt or expanded case", async () => {
  const {ui,controls,location,document,copied} = demo("#rp");
  assert.equal(ui.select.value,"rp");
  assert.equal(ui.select.options.length,14);
  const original = ui.prompt.textContent;
  controls[1].onclick();
  ui.reveal.onclick();
  ui.sample.onclick();
  const draft = ui.draft.value;
  const claim = ui.claim.textContent;
  assert.equal(ui.alerts.children.length,3);
  ui.language.onclick();
  assert.equal(document.documentElement.lang,"en");
  assert.equal(ui.select.value,"rp");
  assert.equal(ui.draft.value,draft);
  assert.equal(ui.avoid.value,"Old University");
  assert.equal(ui.limit.value,"10");
  assert.equal(ui.claim.textContent,claim);
  assert.equal(ui.revision.hidden,false);
  assert.match(ui.prompt.textContent,/Extract a falsifiable claim/);
  assert.match(ui.alerts.children[0].textContent,/Over the limit/);
  assert.equal(location.search,"?lang=en");
  await ui.link.onclick();
  assert.equal(copied(),"https://xyirabbitcc.github.io/study-abroad-skill/?lang=en#rp");
  ui.language.onclick();
  assert.equal(ui.prompt.textContent,original);
  assert.equal(ui.language.textContent,"English");
  assert.equal(ui.draft.value,draft);
  assert.equal(location.search,"");
  ui.clear.onclick();
  assert.equal(ui.alerts.children.length,0);
});

test("All 14 tasks honor the bilingual option and share only task and language", async () => {
  const {ui,copied} = demo("?lang=en&parallel=1#pi");
  assert.equal(ui.parallel.checked,true);
  ui.draft.value = "Fictional private example";
  for (const choice of ui.picks.children) {
    choice.onclick();
    await ui.copy.onclick();
    assert.match(copied(),/Pair each point in English/);
    assert.ok(!copied().includes(ui.draft.value));
    await ui.link.onclick();
    assert.equal(copied(),"https://xyirabbitcc.github.io/study-abroad-skill/?lang=en&parallel=1#" + choice.dataset.key);
    ui.language.onclick();
    assert.match(ui.prompt.textContent,/中英对照回答/);
    ui.language.onclick();
  }
  ui.parallel.checked = false;
  ui.parallel.onchange();
  assert.doesNotMatch(ui.prompt.textContent,/Pair each point/);
  await ui.link.onclick();
  assert.ok(!copied().includes("parallel"));
});
