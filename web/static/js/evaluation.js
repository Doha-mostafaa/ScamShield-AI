import { api, el, hero, start } from "./common.js";
import { has, t } from "./i18n.js";

const root = document.getElementById("evaluation");
root.before(hero(t("eval.title"), t("eval.intro")));
const percent = (x) => (x === null ? "–" : `${(x * 100).toFixed(x > 0 && x < 0.01 ? 2 : 1)}%`);
const number = (column, x, ci) => el("td", { class: "num", "data-label": t(`eval.${column}`), title: ci && t("eval.ci", { a: percent(ci[0]), b: percent(ci[1]) }) }, percent(x),
  ci && el("div", { class: "small" }, el("bdi", { dir: "ltr" }, `${percent(ci[0])}–${percent(ci[1])}`)));

function section(r) {
  const columns = ["precision", "recall", "f1", "fpr", "fnr"];
  return el("section", { class: "set" },
    el("h2", {}, `${t(`set.${r.dataset}`) || r.dataset}: ${t(`split.${r.split}`)}`),
    el("p", {}, `${t("eval.size", { n: r.messages, p: r.positives })} ${t("eval.unknown", { u: percent(r.unknown_rate) })}`),
    has(`warn.${r.dataset}`) && el("p", { class: "soft" }, t(`warn.${r.dataset}`)),
    r.split === "dev" && el("p", { class: "soft" }, t("warn.split.dev")),
    el("div", { class: "table" }, el("table", { class: "scores" },
      el("thead", {}, el("tr", {}, el("th", { scope: "col" }, t("eval.system")), columns.map((c) => el("th", { scope: "col", class: "num" }, t(`eval.${c}`))))),
      el("tbody", {}, Object.entries(r.systems).map(([name, m]) => el("tr", { class: name === "Full system" && "main" }, el("th", { scope: "row" }, name),
        number("precision", m.precision), number("recall", m.recall, m.recall_ci95), number("f1", m.f1),
        number("fpr", m.false_positive_rate, m.false_positive_rate_ci95), number("fnr", m.false_negative_rate)))))),
    el("div", { class: "table matrix" }, el("table", {},
      el("caption", { class: "small" }, t("eval.matrix")),
      el("thead", {}, el("tr", {}, el("th", { scope: "col" }, t("eval.label")), ["High", "Medium", "Low", "Unknown"].map((l) => el("th", { scope: "col", class: "num" }, t(`scale.${l}`))))),
      el("tbody", {}, Object.entries(r.levels_by_label).map(([label, n]) => el("tr", {}, el("th", { scope: "row" }, label), ["High", "Medium", "Low", "Unknown"].map((l) => el("td", { class: "num" }, String(n[l])))))))),
  );
}

start().then(() => api("evaluation")).then((results) => {
  const order = { test: 0, all: 1, dev: 2 };
  results.sort((a, b) => order[a.split] - order[b.split]);
  root.append(...(results.length ? results.map(section) : [el("p", {}, t("eval.none"))]));
}).catch(() => root.append(el("p", { class: "error" }, t("err.network"))));
