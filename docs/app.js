"use strict";

const cases = [
  ["Led 30 interviews.",
   ["团队采访了 30 人。你招募了其中 6 人，并查档核对日期。访谈由另外两位研究者完成。","Your team interviewed 30 people. You recruited six and checked dates in an archive. Two other researchers conducted the interviews."],
   ["你主持了哪一场？哪项工作能说明你的研究判断？","Which interviews did you lead? What shows your research judgment?"],
   "Recruited six of the team’s 30 participants and checked conflicting dates against a local newspaper archive.",
   ["保留团队规模，明确个人贡献。核对日期也比笼统的“参与研究”更值得追问。","Separate the team’s scope from your role. Checking records gives the supervisor a concrete decision to ask about."]],
  ["Newspapers always report the correct closure date.",
   ["报纸记录了公告日期，受访者可能记得最后营业日。部分报纸还缺期。","The newspaper gives an announcement date. Participants may recall the last day of trading. Some issues are missing."],
   ["你比较的是同一个事件吗？什么结果会让你改变结论？","Are these dates for the same event? What would change your conclusion?"],
   "How often do accounts of closures disagree after distinguishing the announcement date from the last day of trading?",
   ["先检验两种日期的定义。若未取得访谈复用许可，先试查公开档案的覆盖范围。","Test the definitions first. Without permission to reuse interviews, begin with a public-record coverage pilot."]],
  ["I am deeply impressed by your outstanding research.",
   ["假设导师用过报纸公告推断停业时间，你查档时发现两种日期不一致。","Suppose the supervisor used newspaper notices to date closures. Your archive work revealed two different dates."],
   ["把我的名字换成别人的，这封信还有哪句话需要改？","Which sentence would change if you addressed this to someone else?"],
   "Your study dates closures from public notices. I found cases where trading ended earlier. Would comparing these dates fit your group’s current work?",
   ["这是一封虚构邮件的核心段落。真实联系前要核对论文方法、自己的证据和项目联系规则。","This is a fictional excerpt. Check the paper, your evidence and the program’s contact rules before writing."]]
];

const byId = id => document.getElementById(id);
const params = new URLSearchParams(location.search);
const sourceEnglish = document.documentElement.lang === "en";
let english = params.has("lang") ? params.get("lang") === "en" : sourceEnglish;
let lang = Number(english);
let currentCase = 0;
const txt = (zh, en) => english ? en : zh;
const list = byId("select");
const draft = byId("draft");
const avoid = byId("avoid");
const limit = byId("limit");
const reveal = byId("reveal");
const feedback = byId("feedback");
const parallel = byId("parallel");
parallel.checked = params.get("parallel") === "1";
const labels = Array.from(document.querySelectorAll("[data-en]"), el => [el, el.dataset.zh || el.textContent]);
const zhTitle = sourceEnglish ? "博士申请与留学文书助手｜研究计划 RP、学术简历 CV 联审 · Study Abroad Skill" : document.title;
const zhPlaceholder = draft.dataset.zhPlaceholder || draft.placeholder;
const repo = byId("repoLink").href;
const baseUrl = "https://xyirabbitcc.github.io/study-abroad-skill/";
const parallelInstruction = [
  "请按要点给出中英对照回答，每项先中文后英文。两版的数字、个人分工和成果状态须一致。按项目规则允许的范围提供帮助，提交正文与评语分开。",
  "Pair each point in English with its Chinese equivalent. Keep numbers, individual roles and publication status consistent. Respect the program’s assistance rules. Keep submission text separate from feedback."
];

function urlFor(url) {
  const target = new URL(url);
  if (english) target.searchParams.set("lang","en");
  else target.searchParams.delete("lang");
  if (parallel.checked) target.searchParams.set("parallel","1");
  else target.searchParams.delete("parallel");
  return target;
}

function updateUrl() {
  // Never include draft text, flags or limits in the shared address.
  const dest = urlFor(location.href);
  if (sourceEnglish && !english) dest.searchParams.set("lang","zh");
  try { history.replaceState(null, "", dest.href); } catch (_) { /* Local file URLs may restrict replacement. */ }
}

function translatePage() {
  document.documentElement.lang = txt("zh-Hans","en");
  document.title = txt(zhTitle,"PhD Application Skill | Research Proposal and Academic CV Review");
  byId("quizLink").href = (sourceEnglish ? "../" : "") + txt("quiz/","quiz/en/");
  for (const [el, zh] of labels) el.textContent = txt(zh,el.dataset.en);
  byId("language").lang = txt("en","zh-Hans");
  byId("tabs").setAttribute("aria-label",txt("案例","Cases"));
  draft.placeholder = txt(zhPlaceholder,draft.dataset.placeholder);
  byId("repoLink").href = txt(repo,repo + "/blob/main/README.en.md");
}
translatePage();

function expand(open) {
  reveal.setAttribute("aria-expanded", String(open));
  byId("revision").hidden = !open;
  reveal.textContent = open ? txt("收起修改 −","Hide revision −") : txt("查看修改 ＋","Show the revision ＋");
}
function showCase(n) {
  currentCase = n;
  const [claim,fact,ask,better,why] = cases[n];
  byId("claim").textContent = claim;
  byId("fact").textContent = fact[lang];
  byId("ask").textContent = ask[lang];
  byId("better").textContent = better;
  byId("why").textContent = why[lang];
  document.querySelectorAll("[data-case]").forEach(b => b.setAttribute("aria-pressed", String(Number(b.dataset.case) === n)));
  expand(false);
}
document.querySelectorAll("[data-case]").forEach(b => b.onclick = () => showCase(Number(b.dataset.case)));
reveal.onclick = () => expand(byId("revision").hidden);
showCase(0);

function setPrompt(index) {
  const item = prompts[index];
  list.value = item[0];
  byId("number").textContent = String(index+1).padStart(2,"0") + " / " + prompts.length;
  byId("task").textContent = item[lang+1];
  byId("prompt").textContent = guidance[lang] + (english ? " " : "") + item[lang+3] +
    (parallel.checked ? "\n\n" + parallelInstruction[lang] : "");
  feedback.textContent = "";
  document.querySelectorAll("#picks button").forEach(b => b.setAttribute("aria-pressed",String(b.dataset.key === item[0])));
}
function choose(index) {
  setPrompt(index);
  try { history.replaceState(null,"","#" + prompts[index][0]); } catch (_) { location.hash = prompts[index][0]; }
}
prompts.forEach((p,i) => {
  list.add(new Option(p[lang+1],p[0]));
  const b = document.createElement("button");
  b.textContent = p[lang+1];
  b.dataset.key = p[0];
  b.onclick = () => choose(i);
  byId("picks").appendChild(b);
});
list.onchange = () => choose(list.selectedIndex);
function route() {
  const index = prompts.findIndex(p => p[0] === location.hash.slice(1));
  if (index !== -1) {
    setPrompt(index);
    byId("library").scrollIntoView();
  }
}
setPrompt(0);
window.addEventListener("hashchange",route);
window.addEventListener("load",route);
async function copy(value,isLink) {
  try {
    await navigator.clipboard.writeText(value);
    feedback.textContent = isLink ? txt("链接已复制","Link copied") : txt("提示词已复制","Prompt copied");
  } catch (_) {
    if (isLink) {
      window.prompt(txt("手动复制链接","Copy this link"),value);
      return;
    }
    const range = document.createRange();
    range.selectNodeContents(byId("prompt"));
    const selection = window.getSelection();
    selection.removeAllRanges();
    selection.addRange(range);
    feedback.textContent = txt("已选中，请手动复制","Selected for manual copying");
  }
}
byId("copy").onclick = () => copy(byId("prompt").textContent,false);
byId("link").onclick = () => copy(urlFor(baseUrl).href + "#" + list.value,true);

const placeholder = /\b(?:TODO|FIXME|TBD|XXX+|INSERT HERE)\b|待(?:核实|补充|填写|替换|确认|填入)|\{\{[^{}\n]{1,100}\}\}|\[\[[^\]\n]{1,100}\]\]|(?:\[|【|<)(?:待|请填|学校|校名|导师|专业|姓名|项目名|日期|机构|院校|insert|your\b|program(?:me)?\b|university\b|school\b|college\b|lab\b|prof(?:essor)?\b|name\b|department\b|faculty\b|date\b|city\b|X+\b)[^\]】>\n]{0,90}(?:\]|】|>)/i;
function normalized(value) {
  return value.normalize("NFKC").toLowerCase().trim().replace(/\s+/gu," ");
}
function hasName(full,key) {
  const word = c => /[a-z0-9]/.test(c || "");
  for (let i = full.indexOf(key); i !== -1; i = full.indexOf(key,i+1)) {
    if ((!word(key[0]) || !word(full[i-1])) && (!word(key[key.length-1]) || !word(full[i+key.length]))) return true;
  }
  return false;
}
function inspect(value,names,cap) {
  const words = value.trim() ? value.trim().split(/\s+/u).length : 0;
  const chars = Array.from(value).length;
  const issues = [];
  if (Number.isInteger(cap) && cap > 0 && words > cap) issues.push(txt("超出词数上限 " + (words-cap) + " 词","Over the limit by " + (words-cap) + " words"));
  const rows = [];
  value.split("\n").forEach((line,i) => { if (placeholder.test(line)) rows.push(i+1); });
  if (rows.length) issues.push(txt("疑似占位符，行号 " + rows.join("、"),"Possible placeholders on lines " + rows.join(", ")));
  const full = normalized(value);
  const keys = new Set(names.split(/[,，;；\n]+/u).map(normalized).filter(Boolean));
  for (const key of keys) if (hasName(full,key)) issues.push(txt("请复核名称 “","Check the name “") + key + "”");
  return {words,chars,issues};
}
function check() {
  const {words,chars,issues} = inspect(draft.value,avoid.value,Number(limit.value));
  byId("words").textContent = words;
  byId("chars").textContent = chars;
  const out = byId("alerts");
  out.replaceChildren();
  out.classList.toggle("clean",!issues.length);
  if (words && !issues.length) issues.push(txt("未命中上述检查项","No flags from these checks"));
  for (const message of issues) {
    const li = document.createElement("li");
    li.textContent = message;
    out.appendChild(li);
  }
  byId("sample").disabled = Boolean(draft.value || avoid.value || limit.value);
}
for (const el of [draft,avoid,limit]) el.addEventListener("input",check);
byId("sample").onclick = () => {
  draft.value = "Dear [Professor],\nI am applying to Old University to study local history.";
  avoid.value = "Old University";
  limit.value = "10";
  check();
};
byId("clear").onclick = () => {
  draft.value = avoid.value = limit.value = "";
  check();
  draft.focus();
};
check();

parallel.onchange = () => {
  setPrompt(list.selectedIndex);
  updateUrl();
};

byId("language").onclick = () => {
  const index = list.selectedIndex;
  const expanded = !byId("revision").hidden;
  english = !english;
  lang = Number(english);
  translatePage();
  const chips = document.querySelectorAll("#picks button");
  prompts.forEach((item,i) => {
    list.options[i].textContent = item[lang + 1];
    chips[i].textContent = item[lang + 1];
  });
  showCase(currentCase);
  expand(expanded);
  setPrompt(index);
  check();
  updateUrl();
};
