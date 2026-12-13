// UI shared by the offline demo and GitHub Pages. No remote runtime dependencies.
const root = document.documentElement;
const byId = (id) => document.getElementById(id);
const reduced = matchMedia("(prefers-reduced-motion: reduce)");
const motionButton = byId("motionBtn");
const motions = new Set();
function animateOnce(node, frames, options) {
  if (root.hasAttribute("data-paused") || !node.animate) return;
  const animation = node.animate(frames, { ...options, fill: "backwards" });
  motions.add(animation);
  animation.onfinish = animation.oncancel = () => motions.delete(animation);
  return animation;
}
function setPaused(paused) {
  root.toggleAttribute("data-paused", paused);
  root.toggleAttribute("data-animate", !paused);
  motionButton.title = paused ? "开启动效" : "暂停动效";
  motionButton.setAttribute("aria-label", motionButton.title);
  if (paused) for (const a of motions) a.cancel();
}
setPaused(reduced.matches);
reduced.addEventListener("change", () => setPaused(reduced.matches));
motionButton.addEventListener("click", () => setPaused(!root.hasAttribute("data-paused")));

// Each cursor flies in on a separate arc, taps, then settles outside the text.
const pilots = [...document.querySelectorAll(".pilot")];
function flyIn() {
  for (const [i, pilot] of pilots.entries()) {
    if (!pilot.offsetWidth) continue;
    const direction = i ? 1 : -1;
    const drift = (x, y, a) =>
      "translate(" + direction * x + "px," + y + "px) rotate(" + direction * a + "deg)";
    animateOnce(
      pilot,
      [
        { opacity: 0, transform: drift(105, 95, 14) },
        { opacity: 1, transform: drift(68, 30, 6), offset: 0.2 },
        { transform: drift(-12, -13, -4), offset: 0.56 },
        { transform: drift(2, 3, 2) + " scale(.92)", offset: 0.78 },
        { transform: "none" },
      ],
      { delay: 320 + i * 260, duration: 1120, easing: "cubic-bezier(.17,.55,.27,1)" },
    );
    animateOnce(
      pilot.querySelector("span"),
      [
        { opacity: 0, transform: "scale(.78)" },
        { opacity: 1, transform: "scale(1)" },
      ],
      { delay: 660 + i * 260, duration: 360, easing: "ease-out" },
    );
  }
}
flyIn();
const intro = document.querySelector(".intro");
function follow(x, y) {
  pilots.forEach((p, i) => {
    p.firstElementChild.style.transform =
      "translate(" + x * (i ? -19 : 24) + "px," + y * (i ? 15 : -18) + "px)";
  });
}
intro.addEventListener("pointermove", (e) => {
  if (e.pointerType !== "mouse" || root.hasAttribute("data-paused")) return;
  const box = intro.getBoundingClientRect();
  follow((e.clientX - box.left) / box.width - 0.5, (e.clientY - box.top) / box.height - 0.5);
});
intro.addEventListener("pointerleave", () => follow(0, 0));

const tabs = [...document.querySelectorAll(".tab-btn")];
const tabBar = document.querySelector(".mac-tabs");
const indicator = document.createElement("span");
indicator.id = "tabIndicator";
tabBar.prepend(indicator);
function alignIndicator() {
  const tab = tabBar.querySelector(".active");
  indicator.style.width = tab.offsetWidth + "px";
  indicator.style.transform = "translateX(" + tab.offsetLeft + "px)";
}
const experimentTitle = byId("experiment-title");
const caption = document.querySelector("#workbench .sec-aside");
const questions = {
  challenge: [experimentTitle.textContent, caption.textContent],
  incentives: [
    "新人破了纪录，原冠军还有奖励吗？",
    "假设 Linux 和 Python 两场比赛各占一半奖励。新人在 Python 赛道挑战原冠军，每轮都换一批新文件。两轮都胜出，才算打破纪录。",
  ],
  demand: [
    "下一轮，谁来决定考什么？",
    "刚才分的是参赛者的奖励。这次分的是下一轮的研究机会。让企业用质押表达需求，看看哪些题目会增加，哪些仍有保障。",
  ],
  search: [
    "如果你是矿工，怎样找出更好的补丁？",
    "轮到你提交方案了。把不同的处理方法和压缩工具搭配起来试一遍。点开任一组，看看为什么体积最小的补丁也可能落选。",
  ],
};
const next = byId("nextStage");
const prompts = [
  "下一步，奖励怎么分？",
  "下一步，谁来出题？",
  "下一步，怎样挑方案？",
  "看我们验证了什么",
];
function selectTab(active) {
  [experimentTitle.textContent, caption.textContent] = questions[active.dataset.tab];
  const index = tabs.indexOf(active);
  byId("stageCount").textContent = "第 " + (index + 1) + " 步 / 共 " + tabs.length + " 步";
  next.textContent = prompts[index];
  next.href = tabs[index + 1] ? "#workbench" : "#evidence";
  for (const tab of tabs) {
    const selected = tab === active;
    tab.classList.toggle("active", selected);
    tab.setAttribute("aria-selected", String(selected));
    tab.tabIndex = selected ? 0 : -1;
    byId("tab-" + tab.dataset.tab).classList.toggle("active", selected);
  }
  alignIndicator();
  if (tabBar.scrollWidth > tabBar.clientWidth)
    tabBar.scrollLeft = active.offsetLeft - (tabBar.clientWidth - active.offsetWidth) / 2;
}
tabs.forEach((tab, i) => {
  tab.id = "switch-" + tab.dataset.tab;
  const panel = byId("tab-" + tab.dataset.tab);
  tab.setAttribute("role", "tab");
  tab.setAttribute("aria-controls", panel.id);
  panel.setAttribute("role", "tabpanel");
  panel.setAttribute("aria-labelledby", tab.id);
  tab.addEventListener("click", () => selectTab(tab));
  tab.addEventListener("keydown", (e) => {
    const target = {
      ArrowLeft: (i + tabs.length - 1) % tabs.length,
      ArrowRight: (i + 1) % tabs.length,
      Home: 0,
      End: tabs.length - 1,
    }[e.key];
    if (target === undefined) return;
    e.preventDefault();
    tabs[target].focus();
    selectTab(tabs[target]);
  });
});
next.addEventListener("click", (event) => {
  const upcoming = tabs[tabs.indexOf(tabBar.querySelector(".active")) + 1];
  if (!upcoming || event.ctrlKey || event.metaKey || event.shiftKey) return;
  event.preventDefault();
  selectTab(upcoming);
  upcoming.focus({ preventScroll: true });
  byId("workbench").scrollIntoView({ block: "start" });
});
selectTab(tabs[0]);
const sizes = new ResizeObserver(alignIndicator);
tabs.forEach((tab) => sizes.observe(tab));
sizes.observe(tabBar);

// The right stack is scaled by the actual byte ratio for the selected cost model.
function stack(x, count, output) {
  const stroke = output ? "var(--emerald)" : "var(--flow-ink)";
  const top = output ? "var(--emerald-light)" : "var(--flow-paper)";
  const side = output ? "var(--emerald)" : "var(--flow-shade)";
  const layer = (i) => {
    const last = i === count - 1;
    const y = 83 + ((count - 1) / 2 - i) * 8;
    return `<g style="animation-delay:${(output ? 360 : 0) + i * 42}ms">
      <g transform="translate(${x} ${y})" stroke="${stroke}" stroke-linejoin="round">
        <path d="M-72 0v4Q-72 6-68 8L-6 37Q0 40 6 37L68 8Q72 6 72 4V0" fill="${side}"/>
        <path d="M-68 -4L-6 -33Q0 -36 6 -33L68 -4Q76 0 68 4L6 33Q0 36-6 33L-68 4Q-76 0-68 -4Z" fill="${last ? top : side}"/>
        <path d="M-68 4L-6 33Q0 36 6 33L68 4" fill="none" stroke="${output ? "#baf5d8" : "#fff"}" opacity=".8"/>
        ${
          last
            ? `<g transform="matrix(1 .47 -1 .47 0 0)" stroke="none" fill="${stroke}">${Array.from(
                { length: 64 },
                (_, n) => {
                  const density = (n * 31 + Math.floor(n / 8) * 13) % 7;
                  return `<rect x="${(n % 8) * 8 - 31}" y="${Math.floor(n / 8) * 8 - 31}" width="6" height="6" rx="1.3" opacity="${0.08 + density * 0.105}"/>`;
                },
              ).join("")}</g>`
            : ""
        }
      </g>
    </g>`;
  };
  return `<g class="flow-stack">${Array.from({ length: count }, (_, i) => layer(i)).join("")}</g>`;
}
function wires(output) {
  const lanes = output ? 5 : 9;
  return Array.from({ length: lanes }, (_, i) => {
    const row = i - (lanes - 1) / 2;
    const edge = 83 + row * (output ? 16 : 12);
    const core = 83 + row * (output ? 7 : 5);
    const d = output
      ? `M480 ${core} C575 ${core} 578 ${edge} 737 ${edge}`
      : `M166 ${edge} C310 ${edge} 324 ${core} 420 ${core}`;
    const kind = output ? " output" : "";
    return `<path class="flow-wire${kind}" d="${d}"/>
      <path class="flow-packet${kind}" d="${d}" pathLength="100" style="animation-duration:${1.85 + (i % 3) * 0.36}s;animation-delay:-${0.24 + i * 0.81}s"/>`;
  }).join("");
}
const logo = document.querySelector(".brand-link path").getAttribute("d");
byId("flow").innerHTML = `
  ${wires(false)}${wires(true)}
  ${stack(150, 9, false)}
  <g transform="translate(450 83)">
    <rect class="flow-ring" x="-44" y="-44" width="88" height="88" rx="25" stroke="var(--brand)" fill="none"/>
    <g class="flow-core">
      <rect x="-39" y="-39" width="78" height="78" rx="22" fill="#085843"/>
      <rect x="-39" y="-42" width="78" height="78" rx="22" fill="#0b7658"/>
      <rect x="-37" y="-40" width="74" height="74" rx="20" fill="none" stroke="#ffffff44"/>
      <path transform="translate(-30 -33) scale(.47)" d="${logo}" fill="white"/>
    </g>
  </g>
  <g id="outputStack"></g>`;
window.updateTransfer = function updateTransfer(raw, best) {
  byId("beforeBytes").textContent = (raw / 1000).toFixed(1) + " KB";
  byId("afterBytes").textContent = (best / 1000).toFixed(1) + " KB";
  byId("byteGain").textContent = ((1 - best / raw) * 100).toFixed(2) + "%";
  byId("outputStack").innerHTML = stack(750, Math.max(1, Math.round((best / raw) * 9)), true);
  animateOnce(
    byId("flow").querySelector(".flow-core"),
    [{ transform: "scale(1)" }, { transform: "scale(.94)" }, { transform: "scale(1)" }],
    { duration: 550 },
  );
  animateOnce(
    byId("byteGain"),
    [
      { opacity: 0.28, transform: "translateY(6px)" },
      { opacity: 1, transform: "none" },
    ],
    { duration: 500 },
  );
};

// A pen drags a selection and uncovers the actual UI underneath it. The overlay
// shares the document's scroll coordinates, so it doesn't need a scroll loop.
const paper = document.querySelector(".frame-shell");
const guides = document.createElement("div");
guides.className = "draft-layer";
guides.setAttribute("aria-hidden", "true");
paper.append(guides);
const inks = ["#088461", "#d56a39", "#755ec3", "#cb4a70", "#2877c1", "#b38a24"];
let nextInk = 0;
const drawings = new Set();
function finishDrawing() {
  for (const a of drawings) a.cancel();
  guides.replaceChildren();
}
let drawingWidth = innerWidth;
window.addEventListener("resize", () => {
  // On phones, collapsing the address bar changes only the viewport height.
  if (innerWidth !== drawingWidth) finishDrawing();
  drawingWidth = innerWidth;
});
paper.addEventListener("pointerdown", (event) => {
  if (event.target.closest("a,button,input,select,label,summary")) finishDrawing();
});
paper.addEventListener("focusin", finishDrawing);
function drawPart(node, delay, framed = true) {
  if (!node || !node.animate || root.hasAttribute("data-paused")) return;
  const bounds = node.getBoundingClientRect();
  if (!bounds.width || !bounds.height) return;
  const sheet = paper.getBoundingClientRect();
  const index = nextInk++ % inks.length;
  const duration = framed ? 1780 : 1490;
  const box = document.createElement("div");
  box.className = "draft-box";
  Object.assign(box.style, {
    left: bounds.left - sheet.left + "px",
    top: bounds.top - sheet.top + "px",
    color: inks[index],
  });
  box.style.setProperty("--tap", delay + duration * 0.6 + "ms");
  if (framed) {
    box.innerHTML = '<div class="draft-frame"><i></i><i></i><i></i><i></i><small></small></div>';
    box.querySelector("small").textContent =
      Math.round(bounds.width) + " × " + Math.round(bounds.height);
  }
  const pen = document.createElement("div");
  pen.className = "draft-pen";
  pen.append(pilots[1].querySelector("svg").cloneNode(true));
  box.append(pen);
  guides.append(box);
  function play(el, frames) {
    const animation = animateOnce(el, frames, { duration, delay });
    drawings.add(animation);
    const done = () => {
      drawings.delete(animation);
      if (el === box) box.remove();
    };
    animation.finished.then(done, done);
  }
  // Use the same time, easing and end point for the clip and the resize handle.
  const grab = { offset: 0.16, easing: "cubic-bezier(.3,.08,.16,1)" };
  const drop = { offset: 0.6 };
  const start = { width: "3px", height: "3px" };
  const end = { width: bounds.width + "px", height: bounds.height + "px" };
  play(box, [
    { ...start, opacity: 0 },
    { offset: 0.08, opacity: 1 },
    { ...grab, ...start },
    { ...drop, ...end },
    { offset: 0.83, opacity: 1 },
    { ...end, opacity: 0 },
  ]);
  const hidden = { clipPath: "inset(0 100% 100% 0)" };
  const open = { clipPath: "inset(-14px)" };
  play(node, [
    hidden,
    { ...grab, ...hidden },
    { ...drop, clipPath: "inset(0px)" },
    { offset: 0.67, ...open },
    open,
  ]);
  const side = index % 2 ? 1 : -1;
  const reach = Math.min(145, sheet.width * 0.17);
  play(pen, [
    { transform: "translate(" + side * reach + "px,-64px) rotate(-16deg)" },
    { offset: 0.12, transform: "translate(" + side * 19 + "px,-16px) rotate(9deg)" },
    { offset: 0.16, transform: "scale(.78)" },
    { offset: 0.31, transform: "rotate(-7deg)" },
    { ...drop, transform: "scale(.86)" },
    { offset: 0.67, transform: "scale(1.12)" },
    { offset: 0.76, transform: "translate(-7px,4px)" },
    { transform: "translate(" + -side * reach + "px," + (42 + index * 8) + "px) rotate(18deg)" },
  ]);
  if (framed) {
    play(box.firstElementChild, [
      { opacity: 0 },
      { offset: 0.15, opacity: 0 },
      { offset: 0.21, opacity: 1 },
      { offset: 0.73, opacity: 1 },
      { offset: 0.85, opacity: 0 },
      { opacity: 0 },
    ]);
    play(box.querySelector("small"), [
      { opacity: 0 },
      { offset: 0.55, opacity: 0 },
      { offset: 0.61, opacity: 1 },
      { opacity: 1 },
    ]);
  }
}

// Draw each card in passes: frame, content, then the fine details. Keep the
// default DOM fully visible for reduced motion, fast navigation and no JS.
function assemble(target) {
  const part = (selector, delay, framed) => drawPart(target.querySelector(selector), delay, framed);
  const group = (selector, delay) =>
    target.querySelectorAll(selector).forEach((el, i) => drawPart(el, delay + i * 105));
  const stagger = target.getBoundingClientRect().left > innerWidth * 0.45 ? 140 : 0;
  if (target.matches(".chapter-copy,.relay li,.findings article")) {
    part("h2,h3", stagger, false);
    target.querySelectorAll("p").forEach((el, i) => drawPart(el, stagger + 190 + i * 160, i === 0));
  } else if (target.matches(".patch-lab")) {
    group(".patch-line", 90);
  } else if (target.matches(".mac-titlebar")) {
    part(".mac-lights", 60, false);
    group(".tab-btn", 180);
  } else if (target.matches(".player")) {
    part("h3", 0, false);
    part(".picks,.btn-primary", 120);
  } else if (target.matches(".transfer")) {
    part("#flow", 150);
    group("figcaption > div", 520);
  } else if (target.matches(".perf-card,.b-card")) {
    drawPart(target, stagger);
    part(".perf-metric,.b-preview", stagger + 320, false);
    part(".perf-desc,h3", stagger + 540);
    part(".micro-stage,p:not(.perf-desc)", stagger + 750, false);
  } else if (target.matches(".sheet")) {
    part(".sheet-head", stagger);
    part(".table-scroll", stagger + 240, false);
  } else if (target.matches(".kpi-band")) {
    group(".kpi-cell", 0);
  } else if (target.matches(".sec-head")) {
    part("h2", 0, false);
    part(".sec-aside", 125);
  } else {
    drawPart(target, stagger);
  }
}
const observer = new IntersectionObserver(
  (entries) => {
    for (const { target, isIntersecting, boundingClientRect } of entries) {
      target.classList.toggle("offstage", !isIntersecting);
      if (!isIntersecting) {
        if (boundingClientRect.top > innerHeight) {
          target.classList.add("awaiting");
          delete target.dataset.seen;
        }
        continue;
      }
      target.classList.remove("awaiting");
      if (target.dataset.seen || boundingClientRect.bottom < 80) continue;
      target.dataset.seen = "1";
      assemble(target);
    }
  },
  { rootMargin: "0px 0px 18px 0px" },
);
document
  .querySelectorAll(
    ".plate,.chapter-copy,.patch-lab,.relay li,.findings article,#workbench .player,.mac-titlebar,.transfer,#tab-challenge .toolbar,#challengeKpis,#tab-challenge .sheet,.sec-head,.perf-card,.b-card,.dl-slot",
  )
  .forEach((el) => {
    el.classList.add("awaiting");
    observer.observe(el);
  });

// Replace only the two changed characters. Compare the reconstructed text
// against the intended notice independently of which button was pressed.
const original = "明天上午八点出发";
const expected = "明天下午三点出发";
const changes = [...expected].flatMap((letter, i) => (letter === original[i] ? [] : [i]));
function writeLetters(container, letters) {
  const cells = letters.map((letter) => {
    const cell = document.createElement("b");
    cell.textContent = letter;
    return cell;
  });
  container.replaceChildren(...cells);
  return cells;
}
writeLetters(byId("oldText"), [...original]);
function deliver(alter, animate) {
  const patch = Array(original.length).fill("");
  for (const i of changes) patch[i] = expected[i];
  if (alter) patch[4] = "五";
  const result = [...original].map((letter, i) => patch[i] || letter);
  const edits = writeLetters(byId("patchText"), patch);
  const received = writeLetters(byId("newText"), result);
  for (const [order, i] of changes.entries()) {
    for (const cell of [edits[i], received[i]]) {
      cell.classList.add("changed");
      cell.classList.toggle("incorrect", result[i] !== expected[i]);
    }
    if (animate) {
      const timing = { duration: 560, delay: order * 140, easing: "cubic-bezier(.16,.75,.26,1)" };
      animateOnce(
        edits[i],
        [{ transform: "scale(.72)" }, { transform: "scale(1.08)" }, { transform: "none" }],
        timing,
      );
      animateOnce(
        received[i],
        [
          { transform: "translateY(-100%)", opacity: 0 },
          { transform: "none", opacity: 1 },
        ],
        timing,
      );
    }
  }
  const ok = result.join("") === expected;
  byId("patchLab").toggleAttribute("data-wrong", !ok);
  byId("patchStatus").textContent = ok
    ? "核验通过。还原的通知与新版完全一致。"
    : "拒收。新版写的是三点，收到的却是五点。";
  byId("applyPatch").textContent = ok ? "再传一次" : "重传正确补丁";
}
deliver(false, false);
byId("applyPatch").addEventListener("click", () => deliver(false, true));
byId("alterPatch").addEventListener("click", () => deliver(true, true));
document.querySelectorAll("a[data-open-tab]").forEach((link) =>
  link.addEventListener("click", () => {
    selectTab(byId("switch-" + link.dataset.openTab));
  }),
);
function revealSection() {
  if (["#features", "#performance"].includes(location.hash)) {
    document.querySelector(".supplement").open = true;
    byId(location.hash.slice(1)).scrollIntoView();
  }
}
window.addEventListener("hashchange", revealSection);
revealSection();

const theme = byId("themeBtn");
theme.addEventListener("click", () => {
  const night = root.dataset.theme !== "night";
  if (night) root.dataset.theme = "night";
  else delete root.dataset.theme;
  theme.setAttribute("aria-pressed", String(night));
  document.querySelectorAll("svg.viz").forEach((chart) => chart.onredraw?.());
});

const screening = byId("screening");
const video = screening.querySelector("video");
byId("watch").addEventListener("click", (e) => {
  if (!screening.showModal || e.metaKey || e.ctrlKey || e.shiftKey) return;
  e.preventDefault();
  if (!video.hasAttribute("src")) video.src = e.currentTarget.href;
  screening.showModal();
  video.play().catch(() => {
    /* Native controls remain available. */
  });
});
screening.addEventListener("click", (e) => {
  if (e.target === screening) screening.close();
});
screening.addEventListener("close", () => {
  video.pause();
  byId("watch").focus({ preventScroll: true });
});
document.querySelectorAll(".copy-btn").forEach((btn) =>
  btn.addEventListener("click", async () => {
    try {
      await navigator.clipboard.writeText(btn.dataset.copy);
      btn.textContent = "已复制";
    } catch {
      const range = document.createRange();
      range.selectNodeContents(btn.previousElementSibling);
      window.getSelection().removeAllRanges();
      window.getSelection().addRange(range);
      btn.textContent = "请手动复制";
    }
    setTimeout(() => {
      btn.textContent = "复制";
    }, 1800);
  }),
);
