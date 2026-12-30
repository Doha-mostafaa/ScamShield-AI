/** The drawings of the site: icons, shield, light beam, road and risk gauge. */

let ids = 0; // gradients need an id that is unique on the page

function svg(tag, attributes = {}, ...children) {
  const node = document.createElementNS("http://www.w3.org/2000/svg", tag);
  for (const [name, value] of Object.entries(attributes)) node.setAttribute(name, value);
  node.append(...children);
  return node;
}
const picture = (width, height, attributes, ...children) => svg("svg", { viewBox: `0 0 ${width} ${height}`, "aria-hidden": "true", ...attributes }, ...children);
const line = (d, attributes) => svg("path", { d, fill: "none", ...attributes });

function gradient(id, direction, stops, tag = "linearGradient") {
  return svg(tag, { id, ...direction }, ...stops.map(([offset, color, opacity = 1]) => svg("stop", { offset, "stop-color": color, "stop-opacity": opacity })));
}

const ICONS = {
  link: "M10 14a4 4 0 0 0 6 .4l3-3a4 4 0 0 0-5.700-5.700L12 7M14 10a4 4 0 0 0-6-.4l-3 3a4 4 0 0 0 5.700 5.700L12 17",
  warning: "M12 4l9 16H3zM12 10v4M12 17v.5",
  clock: "M12 3.500a8.500 8.500 0 1 0 0 17a8.500 8.500 0 1 0 0-17M12 7v5l3.500 2",
  info: "M12 3.500a8.500 8.500 0 1 0 0 17a8.500 8.500 0 1 0 0-17M12 11v5M12 8v.5",
  question: "M12 3.500a8.500 8.500 0 1 0 0 17a8.500 8.500 0 1 0 0-17M9.700 9.500a2.400 2.400 0 1 1 3.300 2.300c-.7.300-1 .8-1 1.700M12 16.500v.3",
  lock: "M6 11h12v9H6zM8.500 11V8a3.500 3.500 0 0 1 7 0v3M12 15v2",
  money: "M3 7h18v10H3zM12 9.500a2.500 2.500 0 1 0 0 5a2.500 2.500 0 1 0 0-5M6 10v4M18 10v4",
  phone: "M6 4h3l1.500 4.500L8.500 10a11 11 0 0 0 5.500 5.500l1.500-2L20 15v3a2 2 0 0 1-2 2C10.500 20 4 13.500 4 6a2 2 0 0 1 2-2",
  scan: "M4 8V5a1 1 0 0 1 1-1h3M16 4h3a1 1 0 0 1 1 1v3M20 16v3a1 1 0 0 1-1 1h-3M8 20H5a1 1 0 0 1-1-1v-3M7 12h10",
  chat: "M5 5h14v10H11l-4 4v-4H5z",
  list: "M9 6h11M9 12h11M9 18h11M4.500 6v.1M4.500 12v.1M4.500 18v.1",
  bars: "M5 20v-7M12 20V5M19 20v-10",
  back: "M20 12H4M10 6l-6 6 6 6",
};
export const icon = (name) => picture(24, 24, { class: `icon icon-${name}` },
  line(ICONS[name], { stroke: "currentColor", "stroke-width": 1.8, "stroke-linecap": "round", "stroke-linejoin": "round" }));

export function shield() {
  const id = `art${++ids}`;
  return picture(120, 120, { class: "shield" },
    gradient(`${id}a`, {}, [[0, "#5fd8ff", 0.75], [1, "#1c7fd0", 0]], "radialGradient"),
    gradient(`${id}b`, { x1: 0, y1: 0, x2: 1, y2: 1 }, [[0, "#fff"], [1, "#a7e6ff"]]),
    svg("circle", { cx: 60, cy: 60, r: 60, fill: `url(#${id}a)` }),
    svg("circle", { cx: 60, cy: 60, r: 38, fill: "#04222e", stroke: "#8fe6ff", "stroke-width": 1.5 }),
    svg("path", { d: "M60 37l18 6.500v15c0 11-7.500 18.500-18 23-10.500-4.500-18-12-18-23v-15z", fill: `url(#${id}b)` }),
    line("M51 55h18M51 63h11", { stroke: "#04222e", "stroke-width": 4, "stroke-linecap": "round" }));
}

/** The shield with a green and a blue bundle of light meeting behind it. */
export function beam() {
  const id = `art${++ids}`;
  const [width, height, count] = [1360, 190, 17];
  const lines = [-1, 1].flatMap((side) => Array.from({ length: count }, (_, i) => {
    const t = i / (count - 1) - 0.5;
    const at = (x, y) => `${(width / 2 + side * x).toFixed(0)} ${(height / 2 + y).toFixed(0)}`;
    const d = `M${at(width / 2 + 20, t * height * 1.05 + side * 23)}C${at(435, -t * height * 0.9 - side * 53)} ${at(272, t * height * 0.5 + side * 38)} ${at(30, t * 26)}`;
    return line(d, { stroke: `url(#${id}${side < 0 ? "g" : "b"})`, "stroke-width": i % 4 ? 1.1 : 2.2, opacity: 0.85 - Math.abs(t) });
  }));
  const box = document.createElement("div");
  box.className = "beam";
  box.append(picture(width, height, { preserveAspectRatio: "xMidYMid slice", class: "lines" },
    gradient(`${id}g`, { x1: 0, x2: 1 }, [[0, "#19d08f", 0.15], [0.7, "#3df0b4"], [1, "#d9fbff", 0.2]]),
    gradient(`${id}b`, { x1: 1, x2: 0 }, [[0, "#2f8fff", 0.15], [0.7, "#6cc4ff"], [1, "#d9fbff", 0.2]]), ...lines), shield());
  return box;
}

/** The road of light on the phone start screen. */
export function road() {
  const id = `art${++ids}`;
  const [x, y] = [195, 300];
  const lanes = Array.from({ length: 9 }, (_, i) => {
    const from = -190 + i * 96;
    return line(`M${from} 522Q${x + (from - x) * 0.18} ${y + 80} ${x} ${y}`, { stroke: "#eafcff", "stroke-width": i % 2 ? 2 : 1, opacity: 0.55 });
  });
  const wings = Array.from({ length: 12 }, (_, i) => {
    const from = 212 + i * 11;
    const look = (side) => ({ stroke: `url(#${id}${side})`, "stroke-width": i % 3 ? 1.1 : 2.4, opacity: 0.35 + i * 0.045 });
    return [line(`M-10 ${from}C70 ${from + 14} 120 ${y - 6 + i} ${x} ${y}`, look("l")), line(`M400 ${from + 8}C320 ${from + 20} 270 ${y - 6 + i} ${x} ${y}`, look("r"))];
  }).flat();
  return picture(390, 516, { preserveAspectRatio: "xMidYMax slice", class: "road" },
    gradient(`${id}f`, { x1: 0, y1: 0, x2: 0, y2: 1 }, [[0, "#2f8fff", 0.1], [1, "#bdf0ff"]]),
    gradient(`${id}l`, { x1: 0, x2: 1 }, [[0, "#2f8fff"], [1, "#d9fbff", 0.9]]),
    gradient(`${id}r`, { x1: 1, x2: 0 }, [[0, "#1f6fe0"], [1, "#d9fbff", 0.9]]),
    svg("path", { d: `M-160 516C20 452 150 362 ${x} ${y}C240 362 370 452 550 516z`, fill: `url(#${id}f)`, opacity: 0.55 }), ...lanes, ...wings);
}

/** Half circle with one part per risk level, lit up to the given level. "Unknown" lights nothing.
 *  The parts are an order (low, medium, high), not a score. `names` adds their labels. */
export function gauge(level, rtl, names) {
  const [cx, cy, radius] = [180, 168, 110];
  const at = (angle, r) => [cx + r * Math.cos((angle * Math.PI) / 180), cy - r * Math.sin((angle * Math.PI) / 180)].map((n) => n.toFixed(1)).join(" ");
  const parts = [[180, 124], [118, 62], [56, 0]];
  if (rtl) parts.reverse();
  const reached = ["Low", "Medium", "High"].indexOf(level);
  const rings = Array.from({ length: 6 }, (_, k) => 60 + k * 7).map((r, k) => line(`M${cx - r} ${cy}a${r} ${r} 0 0 1 ${2 * r} 0`, { stroke: "#7cc0ff", "stroke-opacity": 0.1 + k * 0.03 }));
  return picture(360, 190, { class: "dial", ...(names ? {} : { viewBox: "50 40 260 134" }) }, ...rings, ...parts.flatMap(([from, to], i) => {
    const state = i === reached ? "now" : i < reached ? "passed" : "off";
    const arc = line(`M${at(from, radius)}A${radius} ${radius} 0 0 1 ${at(to, radius)}`, { class: `part ${state}`, "stroke-width": 30 });
    if (!names) return [arc];
    const middle = (from + to) / 2;
    const [x, y] = at(middle, middle === 90 ? 138 : 162).split(" ");
    const label = svg("text", { x, y: Number(y) + 4, "text-anchor": "middle" });
    label.textContent = names[i];
    return [arc, label];
  }));
}
