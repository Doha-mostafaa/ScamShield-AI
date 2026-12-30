import { icon } from "./art.js";
import { api, el, hero, start } from "./common.js";
import { lang, t } from "./i18n.js";

const root = document.getElementById("registry");
root.before(hero(t("registry.title"), t("registry.intro")));

const domain = (d) => el("li", {}, el("p", { class: "mono domain" }, d.domain),
  el("div", { class: "row between" }, el("span", { class: "soft" }, d.status === "verified" ? t("registry.verified", { date: d.last_verified }) : t("registry.provisional")),
    el("a", { href: d.source_url, target: "_blank", rel: "noopener noreferrer", "aria-label": `${t("registry.open")}: ${d.domain}` }, t("registry.open"))));

start().then(() => api("registry")).then((institutions) => {
  if (institutions.some((i) => i.domains.some((d) => d.status !== "verified"))) root.append(el("p", { class: "card" }, t("registry.pending")));
  root.append(el("ul", { class: "tiles wide" }, institutions.map((i) => el("li", { class: "card bank" }, el("h2", {}, lang === "ar" ? i.name_ar : i.name_en),
    i.phones.length > 0 && el("p", { class: "phone" }, icon("phone"), `${t("registry.phone")}: `, el("bdi", {}, i.phones.map((p) => p.number).join(" · "))),
    el("ul", { class: "stack" }, i.domains.map(domain))))));
}).catch(() => root.append(el("p", { class: "error" }, t("err.network"))));
