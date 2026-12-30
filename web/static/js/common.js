import { beam, icon, shield } from "./art.js";
import { lang, switchLanguage, t } from "./i18n.js";

/** Create an element. Text is always inserted as text, never as HTML, because reports
 *  contain messages written by strangers. */
export function el(tag, attributes = {}, ...children) {
  const node = document.createElement(tag);
  for (const [name, value] of Object.entries(attributes)) {
    if (value === undefined || value === null || value === false) continue;
    if (name === "on") for (const [event, handler] of Object.entries(value)) node.addEventListener(event, handler);
    else node.setAttribute(name, value === true ? "" : value);
  }
  node.append(...children.flat().filter((c) => c !== null && c !== undefined && c !== false && c !== ""));
  return node;
}

export class ApiError extends Error {
  constructor(status, detail) { super(typeof detail === "string" ? detail : "INVALID"); this.status = status; }
}

export async function api(path, body) {
  let response;
  try {
    response = await fetch(`/api/${path}`, body && { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) });
  } catch { throw new ApiError(0, "NETWORK"); }
  const data = await response.json().catch(() => ({}));
  if (!response.ok) throw new ApiError(response.status, data.detail);
  return data;
}

/** Heading of a page, under the shield. */
export const hero = (title, ...texts) => el("div", { class: "hero" }, beam(), el("h1", {}, title), texts.map((text) => el("p", { class: "lede" }, text)));

/** The button that switches between English and Arabic. */
export const languageButton = () => el("button", { class: "pill lang", type: "button", lang: lang === "ar" ? "en" : "ar", on: { click: switchLanguage } }, t("switch"));

function layout() {
  const page = document.body.dataset.page;
  for (const node of document.querySelectorAll("[data-t]")) node.textContent = t(node.dataset.t);
  for (const node of document.querySelectorAll("[data-beam]")) node.replaceWith(beam());
  const links = [["check", "/", "scan"], ["how", "/how", "chat"], ["registry", "/registry", "list"], ["evaluation", "/evaluation", "bars"]];
  document.title = `${t(`nav.${page}`)} · ScamShield AI`;
  document.querySelector(".top").append(el("div", { class: "wrap" },
    el("a", { class: "logo", href: "/", dir: "ltr" }, "ScamShield AI"),
    // On a phone this bar moves to the bottom of the screen and uses the short names.
    el("nav", { "aria-label": "ScamShield" }, links.map(([id, href, picture]) => el("a", { href, "aria-current": id === page && "page" },
      icon(picture), el("span", { class: "long" }, t(`nav.${id}`)), el("span", { class: "short" }, t(`tab.${id}`))))),
    languageButton(),
  ));
  document.querySelector(".bottom").append(el("div", { class: "wrap" }, el("p", { class: "small" }, t("footer"))));
  if (page !== "check") try { sessionStorage.setItem("started", "1"); } catch { /* the start screen may show again */ }
}

function askPassword() {
  return new Promise((resolve) => {
    const error = el("p", { class: "error", role: "alert", hidden: true });
    const input = el("input", { type: "password", id: "password", autocomplete: "current-password" });
    const box = el("form", { class: "dialog card" }, shield(), el("h1", {}, t("login.title")), el("label", { for: "password" }, t("login.label")), input, error,
      el("button", { class: "primary", type: "submit" }, t("login.button")));
    box.addEventListener("submit", async (event) => {
      event.preventDefault();
      try { await api("login", { password: input.value }); } catch (e) {
        error.textContent = t(`login.${e.message}`) || t("err.network");
        error.hidden = false;
        input.select();
        return;
      }
      box.remove();
      document.querySelector("main").hidden = false;
      resolve();
    });
    document.querySelector("main").hidden = true;
    document.querySelector("main").after(box);
    input.focus();
  });
}

/** Draw the page frame and ask for the demo password if one is set. */
export async function start() {
  layout();
  const status = await api("status");
  if (!status.signed_in) await askPassword();
  return status;
}
