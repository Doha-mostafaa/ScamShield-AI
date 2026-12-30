import { gauge, icon, road, shield } from "./art.js";
import { api, el, languageButton, start } from "./common.js";
import { lang, SCAM_TYPES_AR, t } from "./i18n.js";

const EXAMPLES = [
  ["NBE", "عزيزي العميل، تم إيقاف حسابك في البنك الأهلي. برجاء تحديث بياناتك خلال ٢٤ ساعة: https://nbe.com.eg.verify-login.com/update", { en: "Fake bank link", ar: "رابط بنك مزيف" }],
  ["", "يا فندم معاك خدمة عملاء البنك، ابعتلنا الكود اللي وصلك دلوقتي عشان الحساب ميتقفلش", { en: "Egyptian Arabic", ar: "عامية مصرية" }],
  ["CIB", "رمز التحقق الخاص بك هو 482913. لا تشارك هذا الرمز مع أي شخص. CIB", { en: "Real-style OTP", ar: "رسالة OTP عادية" }],
  ["", "Your parcel is waiting. Details: https://bit.ly/3xYzAb", { en: "Short link", ar: "رابط مختصر" }],
  ["", "https://c1beg.com/login", { en: "Lookalike domain", ar: "نطاق مشابه" }],
];
const KINDS = ["suspicious", "confirmed", "unverified"];
const SHOWN_ON_PHONE = 4; // more evidence opens with a button there
const ICONS = [ // the first match gives a finding its icon
  [/CREDENTIAL|CODE/, "lock"], [/MONEY|PRIZE|OFFER/, "money"], [/PHONE|NUMBER|CALLBACK/, "phone"], [/URGENCY/, "clock"], [/SENDER|UNPARSEABLE/, "question"],
  [/THREAT|AI_INSTRUCTION/, "warning"], [/ACCOUNT_WORDS|SPELLING|LOOKALIKE|NAME_IN|SAME_NAME|SCRIPT|HIDDEN/, "scan"], [/URL|DOMAIN|LINK|HOSTING|USERINFO/, "link"], [/VERIFICATION/, "chat"],
];
const $ = (id) => document.getElementById(id);
let status;
let allEvidence = false; // the phone view lists the first findings until this is set
let run = 0; // identifies the latest check, so that a late AI answer cannot replace a newer report

const defang = (link) => link.replace(/^http/i, "hxxp").replace(/(?<=[\p{L}\p{N}])\.(?=[\p{L}\p{N}])/gu, "[.]");
const card = (name, ...children) => el("section", { class: `card ${name}` }, ...children);
const scale = ["Low", "Medium", "High"].map((level) => t(`scale.${level}`));
const onPhone = () => matchMedia("(max-width: 640px)").matches;

/** The message with each finding marked. Python counts code points, so the text is split
 *  into code points here as well. */
function markedMessage(report) {
  const chars = Array.from(report.message);
  const spans = report.evidence.filter((e) => e.start !== null && e.source !== "sender");
  const cuts = [...new Set([0, chars.length, ...spans.flatMap((e) => [e.start, e.end])])].sort((a, b) => a - b);
  const bubble = el("p", { class: "marked", dir: "auto" });
  cuts.slice(0, -1).forEach((from, i) => {
    const to = cuts[i + 1];
    const text = chars.slice(from, to).join("");
    const over = spans.filter((e) => e.start <= from && e.end >= to);
    const kind = KINDS.find((k) => over.some((e) => e.kind === k));
    bubble.append(kind ? el("mark", { class: kind, dir: "auto" }, text) : text);
  });
  return bubble;
}

function linkCard(url) {
  const tone = { official: "Low", not_in_registry: url.lookalike_of ? "High" : "Unknown", ip_address: "Medium" }[url.status] ?? "Unknown";
  const anatomy = el("p", { class: "anatomy" });
  if (url.status === "unparseable") anatomy.append(url.raw);
  else {
    const before = url.host.endsWith(url.registrable_domain) ? url.host.slice(0, url.host.length - url.registrable_domain.length) : "";
    anatomy.append(el("span", {}, before), el("strong", {}, url.registrable_domain));
  }
  return el("div", { class: `link tone-${tone}` }, el("div", { class: "anatomy-box" }, anatomy), el("p", { class: "owner" }, t(`status.${url.status}`)),
    url.lookalike_of && el("p", {}, t("links.like", { domain: url.lookalike_of })));
}

function finding(e, reason, extra) {
  const name = ICONS.find(([pattern]) => pattern.test(e.code))?.[1] ?? "info";
  const quote = e.source !== "url" && e.quote; // links have their own card, so they are not repeated here
  return el("li", { class: extra && "extra" }, el("span", { class: "round" }, icon(name)),
    el("div", {}, el("h4", {}, e.title), quote && el("q", { dir: "auto" }, quote), el("p", {}, e.detail), reason && el("p", { class: "reason" }, reason)),
    el("span", { class: "id" }, e.id));
}

function evidenceCard(report) {
  const why = Object.fromEntries(report.explanation.points.map((p) => [p.evidence_id, p.why_it_matters]));
  let shown = 0;
  const groups = KINDS.map((kind) => {
    const items = report.evidence.filter((e) => e.kind === kind);
    if (!items.length) return null;
    const hidden = shown >= SHOWN_ON_PHONE;
    return el("div", { class: `group ${kind} ${hidden ? "extra" : ""}` }, el("h3", {}, t(`kind.${kind}`)), el("p", { class: "small" }, t(`kind.${kind}.note`)),
      el("ul", { class: "findings" }, items.map((e) => finding(e, why[e.id], shown++ >= SHOWN_ON_PHONE))));
  });
  const box = card(allEvidence ? "evidence open" : "evidence", el("h2", {}, t("evidence.title")), groups.some(Boolean) ? groups : el("p", {}, t("evidence.none")));
  if (shown > SHOWN_ON_PHONE) box.append(el("button", { class: "pill more", type: "button", on: { click: () => { allEvidence = true; box.classList.add("open"); } } }, t("evidence.all", { n: shown })));
  return box;
}

function reportAsText(report) {
  const v = report.verdict;
  let message = report.message;
  for (const u of report.urls) message = message.replaceAll(u.raw, defang(u.raw));
  return [`ScamShield AI: ${t(`level.${v.risk_level}`)}`, v.rule_reason, "", message, "",
    ...report.evidence.map((e) => `[${e.id}] ${e.title}. ${defang(e.detail)}`), "", ...report.explanation.recommended_actions.map((a) => `- ${a}`), "", report.explanation.uncertainty].join("\n");
}

const dial = (level, title) => el("div", { class: "gauge" }, gauge(level, lang === "ar", scale), title);

function draw(report, waitingForAi) {
  const v = report.verdict;
  const x = report.explanation;
  const wasReading = $("report").contains(document.activeElement) || $("aside").contains(document.activeElement);
  const fact = (name, value) => el("div", {}, el("dt", {}, name), el("dd", {}, value));
  const copy = el("button", { class: "pill", type: "button", on: { click: async () => {
    await navigator.clipboard.writeText(reportAsText(report));
    copy.textContent = t("copied");
  } } }, t("copy"));

  // On a phone and a narrow window both columns become one, in the order set in style.css.
  $("aside").replaceChildren(
    card("message", el("h2", {}, t("message.title")), report.sender && el("p", { class: "small" }, t("from", { sender: report.sender })), markedMessage(report)),
    ...(report.urls.length ? [card("links", el("h2", {}, t("links.title")), report.urls.map(linkCard), el("p", { class: "small" }, t("links.note")))] : []),
    card("limits", el("h2", {}, t("limits.title")), v.confidence_reasons.map((r) => el("p", {}, r)), el("p", { class: "small" }, x.uncertainty)),
  );
  $("report").replaceChildren(...[
    card(`verdict tone-${v.risk_level}`, dial(v.risk_level, el("h2", { id: "verdict", tabindex: "-1" }, t(`level.${v.risk_level}`))),
      el("div", { class: "reasoning" }, el("p", { class: "why" }, v.rule_reason),
        el("dl", { class: "facts" }, fact(t("type"), lang === "ar" ? SCAM_TYPES_AR[v.scam_type] : v.scam_type), fact(t("confidence"), t(`conf.${v.confidence}`)), fact(t("rule"), v.rule_id)), copy)),
    el("ul", { class: "counts" }, KINDS.map((kind) => {
      const n = report.evidence.filter((e) => e.kind === kind).length;
      return el("li", { class: `card ${n ? kind : ""}` }, el("strong", {}, String(n)), " ", el("span", {}, t(`kind.${kind}`)));
    })),
    card("do", el("h2", {}, t("do.title")), el("ol", { class: "steps" }, x.recommended_actions.map((a) => el("li", {}, el("p", {}, a))))),
    // The standard summary only repeats the verdict above, so it is shown for AI text or a notice.
    (waitingForAi || report.explanation_source === "llm" || report.notes.length > 0) && card("explain", el("h2", {}, t("explain.title")),
      report.explanation_source === "llm" && el("p", {}, x.summary),
      el("p", { class: "small" }, waitingForAi ? t("explain.waiting") : t(`explain.${report.explanation_source}`)),
      report.notes.map((n) => el("p", { class: "small" }, t(`note.${n}`)))),
    evidenceCard(report),
    report.guidelines.length > 0 && card("sources", el("h2", {}, t("sources.title")),
      el("ul", {}, report.guidelines.map((g) => el("li", {}, el("a", { href: g.source_url, target: "_blank", rel: "noopener noreferrer" }, g.source_name), el("p", { dir: "auto" }, g.text.split("\n").slice(1).join(" ")))))),
  ].filter(Boolean));
  document.body.classList.add("has-result");
  if (wasReading) $("verdict").focus({ preventScroll: true });
}

function drawEmpty() {
  const [before, domain] = t("empty.sample").split("verify-login.com");
  $("report").replaceChildren(card("empty", dial("", null),
    el("div", {}, el("p", { class: "marked", dir: "auto" }, before, el("mark", { class: "suspicious" }, "verify-login.com"), domain), el("p", { class: "soft" }, t("empty.text")))));
}

/** On a phone the result replaces the form, and the phone's own Back button returns to it. */
function openResult() {
  $("verdict").focus({ preventScroll: true });
  if (onPhone()) {
    if (!history.state?.result) history.pushState({ result: true }, "");
    scrollTo(0, 0);
  } else if (matchMedia("(max-width: 900px)").matches) $("verdict").closest(".card").scrollIntoView();
}
function closeResult() {
  document.body.classList.remove("has-result");
  scrollTo(0, 0);
}

function welcome() {
  $("welcome").prepend(road(), languageButton(), shield());
  $("begin").addEventListener("click", () => {
    try { sessionStorage.setItem("started", "1"); } catch { /* the start screen may show again */ }
    document.documentElement.classList.remove("first-visit");
    ($("password") ?? $("ask")).focus({ preventScroll: true });
  });
}

function showError(text) {
  $("error").textContent = text;
  $("error").hidden = !text;
}

async function check(event) {
  event?.preventDefault();
  const message = $("message").value.trim();
  showError("");
  if (!message) { showError(t("err.empty")); $("message").focus(); return; }
  if (Array.from(message).length > status.max_chars) { showError(t("err.long", { max: status.max_chars })); return; }
  const mine = ++run;
  const body = { message, sender: $("sender").value.trim(), language: lang };
  const useAi = status.ai === "ready" && $("ai").checked;
  $("submit").disabled = true;
  $("submit").textContent = t("check.busy");
  let report;
  try {
    report = await api("analyze", body);
    if (mine !== run) return;
    allEvidence = false;
    draw(report, useAi);
    openResult();
  } catch (error) {
    if (error.status === 401) location.reload();
    showError(error.status ? error.message : t("err.network"));
    return;
  } finally {
    $("submit").disabled = false;
    $("submit").textContent = t("check.submit");
  }
  if (!useAi) return;
  try {
    const full = await api("analyze", { ...body, use_ai: true });
    if (mine !== run) return;
    draw(full, false);
    $("live").textContent = t(`explain.${full.explanation_source}`);
  } catch {
    if (mine === run) draw({ ...report, notes: ["LLM_FAILED"] }, false);
  }
}

function showAiState() {
  const ready = status.ai === "ready";
  $("ai-row").hidden = !ready && status.ai !== "loading";
  $("ai").disabled = !ready;
  $("ai-label").textContent = ready ? t("ai.ready", { model: status.ai_model }) : t("ai.loading");
  if (status.ai === "loading") setTimeout(async () => { try { status = await api("status"); } catch { /* try again */ } showAiState(); }, 5000);
}

const count = () => { $("count").textContent = `${Array.from($("message").value).length}/${status.max_chars}`; };

welcome();
drawEmpty();
$("back").append(icon("back"));
$("back").setAttribute("aria-label", t("result.back"));
$("back").addEventListener("click", () => { closeResult(); if (history.state?.result) history.back(); });
addEventListener("popstate", closeResult);
start().then((s) => {
  status = s;
  showAiState();
  count();
  $("form").addEventListener("submit", check);
  $("message").addEventListener("input", count);
  $("examples").append(...EXAMPLES.map(([sender, message, name]) => el("li", {}, el("button", { class: "chip", type: "button", on: { click: () => {
    $("message").value = message; $("sender").value = sender; count(); check();
  } } }, name[lang]))));
}).catch(() => showError(t("err.network")));
