// PowerPoint layout and type. build_deck.py supplies the Chinese copy, evidence,
// media and speaker notes, then attaches native video relationships and timing.
import fs from "node:fs/promises";
import path from "node:path";
import { pathToFileURL } from "node:url";
import { Presentation, PresentationFile } from "@oai/artifact-tool";

const dir = process.cwd();
const helper = (name) => path.join(process.env.PRESENTATIONS_HOME, "container_tools", name);
const { makeSpeakerNotesParagraphs, finalizePresentation } = await import(
  pathToFileURL(helper("artifact_tool_utils.mjs"))
);
const { defineLayoutSlot, fillLayoutSlot, addSlideNumber } = await import(
  pathToFileURL(helper("native_layout_slots.mjs"))
);
const family = "PingFang SC";
const fontPolicy = { basis: "design", families: [family] };
const tablePages = [7, 8, 9];
const requirements = {
  explicitTotalSlideCount: 9,
  requiredNativeTableOwnerSlides: tablePages,
  requiredNativeChartOwnerSlides: [],
};
const paper = "#F6F4EF",
  ink = "#121417",
  sub = "#494E57",
  green = "#0B6B52",
  red = "#C83226",
  ochre = "#A65E0A",
  hair = "#DDD9CE";
const palette = { ink, sub, green, red, ochre };
const body = (px) => (px * 96) / 72;
const pos = (left, top, width, height) => ({ left, top, width, height });
const blank = { style: "solid", fill: "none", width: 0 };
function type(size, color = ink, bold = false, alignment = "left") {
  return {
    typeface: family,
    fontSize: body(size),
    bold,
    color,
    alignment,
    verticalAlignment: "middle",
    autoFit: "none",
    wrap: "none",
    insets: { left: 0, right: 0, top: 0, bottom: 0 },
  };
}
function word(slide, name, copy, position, size, c = ink, heavy = false, align = "left") {
  if (!copy) throw new Error("Missing " + name);
  const shape = slide.shapes.add({
    name,
    geometry: "textbox",
    position,
    fill: "none",
    line: blank,
  });
  shape.text = copy;
  shape.text.style = type(size, c, heavy, align);
}
function rule(slide, x, y, w, h, color = hair) {
  slide.shapes.add({
    name: "Caliper rule",
    geometry: "rect",
    position: pos(x, y, w, h),
    fill: color,
    line: blank,
  });
}
async function picture(slide, filename, alt, position) {
  const data = await fs.readFile(filename);
  slide.images.add({
    blob: data.buffer.slice(data.byteOffset, data.byteOffset + data.byteLength),
    alt,
    contentType: "image/png",
    position,
    fit: "contain",
  });
}
function slot(layout, name, kind, index, position, size, c = ink, bold = false) {
  return defineLayoutSlot(layout, {
    name,
    type: kind,
    index,
    position,
    style: type(size, c, bold),
  });
}
function film(slide, page) {
  rule(slide, 898, 221, 1.5, 426);
  for (const [y, copy, size, color, bold] of page.lines) {
    const h = Math.ceil(body(size) * 1.37);
    word(slide, "Finding", copy, pos(932, y - h / 2, 323, h), size, palette[color], !!bold);
  }
}
function evidence(slide, page) {
  const values = page.table;
  const widths = page.widths;
  const rows = values.length;
  const w = widths.reduce((a, b) => a + b, 0);
  const table = slide.tables.add({
    rows,
    columns: widths.length,
    left: 54,
    top: 242,
    width: w,
    height: 278,
    values,
    columnWidths: widths,
  });
  table.styleOptions = { headerRow: false, bandedRows: false, firstColumn: false };
  const none = { style: "solid", width: 0, fill: "none" };
  for (const [i, row] of values.entries()) {
    table.rows[i].height = i === 0 ? 58 : 220 / (rows - 1);
    for (const [j] of row.entries()) {
      const cell = table.getCell(i, j);
      cell.fill = paper;
      cell.margins = { left: 5, right: 8, top: 4, bottom: 4 };
      cell.anchor = "center";
      const isLast = j === row.length - 1;
      cell.text.style = type(
        i === 0 ? 15 : 17.5,
        i === 0 ? sub : ink,
        isLast && i > 0,
        j === 0 ? "left" : "right",
      );
      cell.borders = {
        top: none,
        left: none,
        right: none,
        bottom: { style: "solid", width: i === 0 ? 2 : 1.1, fill: i === 0 ? ink : hair },
      };
    }
  }
  const [tag, metric, detail, note, color] = page.highlight;
  word(slide, "Panel heading", tag, pos(859, 247, 380, 50), 18, ink, true);
  word(
    slide,
    "Result",
    metric,
    pos(855, 315, 400, 115),
    page.metricSize ?? 52,
    palette[color],
    true,
  );
  word(slide, "Meaning", detail, pos(859, 450, 391, 54), 17.5, sub);
  rule(slide, 54, 578, 1172, 1.5);
  word(slide, "Interpretation", note, pos(54, 602, 1172, 58), 20, ink, true);
}

async function build() {
  const data = JSON.parse(await fs.readFile("slides.json", "utf8"));
  const deck = Presentation.create({ slideSize: { width: 1280, height: 720 } });
  const coverMaster = deck.masters.add("Diffgolf cover");
  const front = deck.layouts.add("Opening");
  front.setParentLayoutId(coverMaster.id);
  const mast = deck.masters.add("Diffgolf");
  const normal = deck.layouts.add("Pitch and evidence");
  normal.setParentLayoutId(mast.id);
  const title = slot(normal, "Title", "title", 0, pos(52, 63, 1188, 76), 32, ink, true);
  const subtitle = slot(normal, "Subtitle", "subtitle", 1, pos(54, 145, 1182, 47), 18, sub);
  const brand = slot(front, "Title", "title", 0, pos(57, 181, 572, 164), 80, ink, true);
  const lead = slot(front, "Subtitle", "subtitle", 1, pos(60, 365, 570, 68), 26, green, true);
  await picture(mast, "mark.png", "Diffgolf", pos(53, 23, 30, 31.63));
  word(mast, "Wordmark", "Diffgolf", pos(96, 17, 140, 40), 16, ink, true);
  addSlideNumber(mast, { position: pos(1155, 16, 70, 44), style: type(15, green, true, "right") });
  for (const [index, page] of data.entries()) {
    const s = deck.slides.add({ layoutId: index === 0 ? front.id : normal.id });
    s.background.fill = paper;
    for (const heading of [page.title, page.subtitle]) {
      if (/[。.]$/u.test(heading)) throw new Error(heading);
    }
    fillLayoutSlot(s, index === 0 ? brand : title, page.title);
    fillLayoutSlot(s, index === 0 ? lead : subtitle, page.subtitle);
    if (index === 0) {
      await picture(
        s,
        "cover.png",
        "车载固件、云端托管和模型微调共用一套压缩测试",
        pos(640, 90, 640, 540),
      );
      word(
        s,
        "Event",
        "2026  Shenzhen Proof of Intelligence AI Ideathon",
        pos(60, 38, 840, 48),
        15,
        sub,
        true,
      );
      word(
        s,
        "Track",
        "TRACK 1    /    BUILD A SUBNET",
        pos(857, 38, 362, 48),
        14,
        sub,
        true,
        "right",
      );
      word(s, "Hook", page.hook, pos(60, 444, 564, 60), 19, ink);
      rule(s, 60, 619, 520, 2, green);
      word(s, "Team", "Diffgolf     /     Beautifulremi", pos(60, 631, 552, 53), 15.5, sub, true);
    } else if (index <= 4) {
      await picture(s, "poster" + index + ".png", page.title, pos(16, 189, 864, 486));
      film(s, page);
    } else if (index === 5) {
      await picture(s, "update.png", "旧版加补丁，原样还原新版", pos(38, 234, 610, 285.9375));
      for (const [x, label] of [
        [131, "旧版"],
        [307, "补丁"],
        [534, "完整新版"],
      ])
        word(s, "File", label, pos(x - 75, 499, 150, 48), 17.5, ink, true, "center");
      for (const [i, [action, detail]] of page.plan.entries()) {
        const y = 222 + i * 121;
        word(s, "Panel heading", action, pos(701, y, 530, 53), 21, ink, true);
        word(s, "Pilot step", detail, pos(701, y + 54, 546, 46), 17, sub);
      }
      rule(s, 54, 599, 1172, 1.5);
      word(s, "Invitation", page.close, pos(54, 612, 1170, 66), 23, green, true);
    } else evidence(s, page);
    s.speakerNotes.text = makeSpeakerNotesParagraphs({ cues: page.cues, sources: page.sources });
  }
  await (await PresentationFile.exportPptx(deck)).save("print.pptx");
}
if (process.argv[2] === "finalize") {
  await fs.mkdir("out", { recursive: true });
  await finalizePresentation({
    ...requirements,
    workspaceDir: dir,
    candidatePath: path.join(dir, "candidate.pptx"),
    finalPath: path.join(dir, "out", "deck.pptx"),
    pythonExecutable: process.env.RUNTIME_PYTHON,
    integrityValidatorPath: helper("inspect_presentation_package_integrity.py"),
    layoutValidatorPath: helper("inspect_presentation_layout_geometry.py"),
    layoutArgs: [
      "--expected-slide-size-emu",
      "12192000,6858000",
      "--validate-bullet-geometry",
      ...tablePages.flatMap((n) => ["--require-native-table-slide", String(n)]),
    ],
    fontPolicy,
    verifyArtifactToolImport: true,
    receiptPath: path.join(dir, "validation.json"),
  });
} else await build();
