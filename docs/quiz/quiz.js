"use strict";

// Answers are local to this document. Links never contain selections or scores.
const english = document.documentElement.lang === "en";
const t = (zh, en) => english ? en : zh;
const id = name => document.getElementById(name);
const cards = Array.from(document.querySelectorAll(".question"));
const practice = Array.from(document.querySelectorAll("#practice li"));
const marks = Array.from(document.querySelectorAll(".markers i"));
const answers = new Map();
const initialTitle = id("score").textContent;
const link = document.querySelector('link[rel="canonical"]').href;

function refresh() {
  const n = answers.size;
  id("count").textContent = t("已答 " + n + " / 3", n + " / 3 answered");
  marks.forEach((marker,i) => { marker.className = answers.has(i) ? "done" : ""; });
  const finished = n === cards.length;
  const count = Array.from(answers.values()).filter(Boolean).length;
  id("score").textContent = finished ?
    t("你选对了 " + count + " / 3 题。", count + " / 3 supported claims.") : initialTitle;
  practice.forEach((item,i) => { item.hidden = finished && count < cards.length && answers.get(i); });
}

function choose(card, index, selected) {
  if (answers.has(index)) return;
  const key = Number(card.dataset.answer);
  const correct = key === selected;
  const options = card.querySelectorAll("button");
  const result = card.querySelector(".judgment");
  answers.set(index,correct);
  options.forEach((option, k) => {
    option.disabled = true;
    option.classList.toggle("supported", k === key);
    option.classList.toggle("unsupported", k === selected && !correct);
  });
  const letter = "ABC"[key];
  result.textContent = correct
    ? t("选对了。证据支持 " + letter + "。", "Correct. The evidence supports " + letter + ".")
    : t("你选了 " + "ABC"[selected] + "。证据支持 " + letter + "。",
        "You picked " + "ABC"[selected] + ". The evidence supports " + letter + ".");
  card.querySelector("details").open = true;
  refresh();
  result.tabIndex = -1;
  result.focus({preventScroll:true});
  result.scrollIntoView({block:"nearest"});
}

async function share(status) {
  try {
    await navigator.clipboard.writeText(link);
    status.textContent = t("已复制空白题目链接，不含作答记录。", "Quiz link copied. Answers stay private.");
  } catch {
    window.prompt(t("复制空白题目链接", "Copy the quiz link"), link);
  }
}
id("share").onclick = () => share(id("shared"));
id("shareEnd").onclick = () => share(id("sharedEnd"));
id("reset").onclick = () => {
  answers.clear();
  cards.forEach(card => {
    card.querySelectorAll("button").forEach(button => {
      button.disabled = false;
      button.classList.remove("supported","unsupported");
    });
    card.querySelector("details").open = false;
  });
  id("shared").textContent = id("sharedEnd").textContent = "";
  refresh();
  cards[0].querySelector("button").focus();
  window.scrollTo({top:0});
};
cards.forEach((card,i) => {
  const details = card.querySelector("details");
  details.querySelector("summary").hidden = true;
  card.querySelectorAll("button").forEach((button, k) => {
    button.onclick = () => choose(card,i,k);
  });
});
for (const key of ["meter","share","shareEnd","reset"]) id(key).hidden = false;
refresh();
