import { gauge } from "./art.js";
import { api, el, hero, start } from "./common.js";
import { lang, t } from "./i18n.js";

const root = document.getElementById("how");
const LEVELS = ["High", "Medium", "Low", "Unknown"]; // the order of "how.levels.list"
root.before(hero(t("how.title"), t("how.intro")));
root.append(
  el("ol", { class: "tiles wide stages" }, t("how.stages").map(([title, text]) => el("li", { class: "card" }, el("h2", {}, title), el("p", {}, text)))),
  el("h2", {}, t("how.levels")),
  el("ul", { class: "tiles four" }, t("how.levels.list").map(([name, text], i) => el("li", { class: `card level tone-${LEVELS[i]}` }, gauge(LEVELS[i], lang === "ar"), el("h3", {}, name), el("p", {}, text)))),
  el("h2", {}, t("how.limits")), el("ul", { class: "card bullets" }, t("how.limits.list").map((item) => el("li", {}, el("span", {}, item)))),
);
start().then(() => api(`rules?language=${lang}`)).then((rules) => {
  root.append(el("h2", {}, t("how.rules")), el("p", { class: "note" }, t("how.rules.note")),
    el("div", { class: "table" }, el("table", {}, el("tbody", {}, rules.map((r) => el("tr", {}, el("th", { scope: "row" }, r.id),
      el("td", { class: `level-name tone-${r.level}` }, t(`level.${r.level}`)), el("td", {}, r.reason)))))));
}).catch(() => root.append(el("p", { class: "error" }, t("err.network"))));
