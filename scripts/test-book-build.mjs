import assert from "node:assert/strict";
import fs from "node:fs/promises";
import path from "node:path";
import puppeteer from "puppeteer";
import { appendixPaths, bookSections, collectBook, createBookRenderer, diagramControls, diagramDialog, findBrowser, makePdfResourceLinksPortable, publishCompanion, publishVisualAssets, styles } from "./build-book.mjs";
import { PDFDocument, PDFName, PDFString } from "pdf-lib";
import { pathToFileURL } from "node:url";

const root = path.resolve(import.meta.dirname, "..");
const fixtures = () => [
  {
    id: "chapter-01", number: 1, title: "Chapter 01: First",
    path: path.join(root, "modules", "01-test", "chapters", "01-first.md"),
    source: `# Chapter 01: First

**On this page**
- [Overview](#overview)
- [Second](../../02-test/chapters/02-second.md#overview)
- [Module](../README.md#overview)
- [Appendix](../../../back-matter/appendix-e-standards-and-evidence-maintenance.md#overview)
- [Appendix root](../../../back-matter/appendix-e-standards-and-evidence-maintenance.md)
- [Companion](../../../case-study/northstar/README.md)
- [Companion code](../../../case-study/northstar/reference.py)
- [Animation](../../../visuals/agent-system-journey/index.html)
- [Transcript](../../../visuals/agent-system-journey/transcript.md)
- [External](https://example.com/chapter.md#overview)

**Navigation:** Remove this repository navigation.

## Overview

\`\`\`mermaid
flowchart LR
  A[Input] --> B[Output]
\`\`\`

## Overview

[Duplicate](#overview-1)
`,
  },
  {
    id: "chapter-02", number: 2, title: "Chapter 02: Second",
    path: path.join(root, "modules", "02-test", "chapters", "02-second.md"),
    source: "# Chapter 02: Second\n\n## Overview\n\n[First](../../01-test/chapters/01-first.md#chapter-01-first)\n",
  },
  {
    id: "module-01", title: "Module 01: Test",
    path: path.join(root, "modules", "01-test", "README.md"),
    source: "# Module 01: Test\n\n## Overview\n",
  },
  {
    id: "appendix-e", title: "Appendix E: Test",
    path: appendixPaths[4], source: "# Appendix E: Test\n\n## Overview\n",
  },
];

async function rendererTests() {
  const pdf = await PDFDocument.create();
  const pdfPage = pdf.addPage();
  const local = pathToFileURL(path.join(root, "build", "book", "companion", "northstar", "index.html")).href;
  const action = pdf.context.obj({ S: "URI", URI: PDFString.of(local) });
  pdfPage.node.set(PDFName.of("Annots"), pdf.context.obj([pdf.context.obj({ A: action })]));
  assert.equal(makePdfResourceLinksPortable(pdf), 1);
  assert.equal(action.get(PDFName.of("URI")).decodeText(), "../docs/companion/northstar/index.html");
  assert.equal(makePdfResourceLinksPortable(pdf), 0);
  const documents = fixtures();
  const renderer = createBookRenderer(documents);
  for (const document of documents) document.body = renderer.render(document);
  const html = documents[0].body;
  for (const id of ["chapter-01--overview", "chapter-01--overview-1"]) assert.ok(html.includes(`id="${id}"`), id);
  for (const href of ["#chapter-01--overview", "#chapter-01--overview-1", "#chapter-02--overview", "#module-01--overview", "#appendix-e--overview", "#appendix-e", "visuals/agent-system-journey/index.html", "visuals/agent-system-journey/transcript.md", "https://example.com/chapter.md#overview", "companion/northstar/index.html", "companion/northstar/reference.py"]) {
    assert.ok(html.includes(`href="${href}"`), href);
  }
  assert.ok(documents[1].body.includes('href="#chapter-01"'));
  assert.ok(html.includes("On this page"));
  assert.ok(!html.includes("Remove this repository navigation"));
  assert.ok(html.includes('aria-labelledby="chapter-01-figure-1-caption"'));
  assert.ok(html.includes("Figure 1.1: Overview"));
  assert.ok(html.includes('aria-haspopup="dialog"'));
  assert.throws(() => renderer.rewrite("#missing-heading", documents[0]), /Unknown book fragment/);
  const sections = bookSections([{ ...documents[2], number: 1, chapters: documents.slice(0, 2) }]);
  assert.equal((sections.match(/rel="prev"/g) ?? []).length, 1);
  assert.equal((sections.match(/rel="next"/g) ?? []).length, 1);
  assert.equal(appendixPaths.length, 5);
  const { modules } = await collectBook();
  const actual = [...modules.flatMap((module) => [module, ...module.chapters]), ...await Promise.all(appendixPaths.map(async (file, index) => ({
    id: `appendix-${String.fromCharCode(97 + index)}`, title: `Appendix ${index}`, path: file, source: await fs.readFile(file, "utf8"),
  })))];
  const actualRenderer = createBookRenderer(actual);
  const ids = new Set(["contents", "reader-guide", "glossary", "references", ...actual.map((document) => document.id)]);
  const bodies = [];
  for (const document of actual) {
    for (const id of document.fragments.values()) {
      if (id === document.id) continue;
      assert.ok(!ids.has(id), `Duplicate section anchor: ${id}`);
      ids.add(id);
    }
    const body = actualRenderer.render(document);
    assert.ok(!/href="(?:\.\.\/)+[^"]*"/.test(body), `Source-relative link escaped the generated reader: ${document.path}`);
    if (document.id === "chapter-39") {
      assert.ok(body.includes('href="#chapter-18--mcp-migration-separate-wire-state-from-business-state"'), "Chapter 39 must retain Chapter 18's migration subsection");
    }
    bodies.push(body);
  }
  for (const body of bodies) {
    for (const [, id] of body.matchAll(/id="([^"]+)"/g)) ids.add(id);
  }
  for (const body of bodies) {
    for (const [, fragment] of body.matchAll(/href="#([^"]+)"/g)) {
      const id = decodeURIComponent(fragment.replaceAll("&amp;", "&"));
      assert.ok(ids.has(id), `Missing fragment target: ${id}`);
    }
  }
  const assetCheck = path.join(root, ".book-build-asset-check");
  await fs.mkdir(assetCheck);
  try {
    await publishVisualAssets(assetCheck);
    await publishCompanion(assetCheck);
    for (const [file, source] of [
      ["reference.py", path.join(root, "case-study", "northstar", "reference.py")],
      ["test_northstar_reference.py", path.join(root, "tests", "test_northstar_reference.py")],
    ]) {
      assert.deepEqual(await fs.readFile(path.join(assetCheck, "companion", "northstar", file)), await fs.readFile(source));
    }
    const companion = await fs.readFile(path.join(assetCheck, "companion", "northstar", "index.html"), "utf8");
    for (const href of ["reference.py", "test_northstar_reference.py", "architecture-contract.html"]) assert.ok(companion.includes(`href="${href}"`));
    assert.ok(!companion.includes('href="architecture-contract.md"'));
    await fs.access(path.join(assetCheck, "companion", "northstar", "architecture-contract.html"));
    for (const file of ["index.html", "script.js", "scenes.js", "styles.css", "transcript.md"]) {
      const published = await fs.readFile(path.join(assetCheck, "visuals", "agent-system-journey", file));
      const source = await fs.readFile(path.join(root, "visuals", "agent-system-journey", file));
      assert.deepEqual(published, source, `Published asset differs: ${file}`);
    }
    await assert.rejects(fs.access(path.join(assetCheck, "visuals", "agent-system-journey", "tests")));
  } finally {
    await fs.rm(assetCheck, { recursive: true, force: true });
  }
  console.log("Renderer, navigation, diagram labels, Appendix E, and repository anchor checks passed.");
}

async function browserTests() {
  const browser = await puppeteer.launch({ executablePath: await findBrowser(), headless: true, args: ["--disable-gpu"] });
  try {
    const page = await browser.newPage();
    await page.setViewport({ width: 390, height: 844 });
    await page.setContent(`<html><head><style>${styles("")}</style></head><body>
      <figure class="diagram" id="chapter-01-figure-1"><div class="mermaid" role="img" aria-label="Figure 1.1: Test">
      <svg id="diagram-svg" viewBox="0 0 800 400"><style>#diagram-svg path { stroke: red; }</style><defs><marker id="arrow"></marker></defs><path marker-end="url(#arrow)"></path></svg></div>
      <figcaption>Figure 1.1: Test</figcaption><button class="web-only diagram-expand" data-diagram="chapter-01-figure-1">View full size</button></figure>
      ${diagramDialog}</body></html>`);
    await page.evaluate(diagramControls);
    assert.equal(await page.$eval("dialog", (dialog) => getComputedStyle(dialog).display), "none");
    await page.focus(".diagram-expand");
    await page.keyboard.press("Enter");
    assert.ok(await page.$eval("dialog", (dialog) => dialog.open));
    assert.equal(await page.$eval("dialog h2", (title) => title.textContent), "Figure 1.1: Test");
    assert.equal(await page.$eval("dialog path", (element) => element.getAttribute("marker-end")), "url(#fullsize-arrow)");
    assert.ok(await page.$eval("dialog style", (element) => element.textContent.includes("#fullsize-diagram-svg path")));
    assert.equal(await page.$eval("dialog [data-close]", (element) => element === document.activeElement), true);
    await page.keyboard.press("+");
    assert.equal(await page.$eval("dialog output", (element) => element.textContent), "125%");
    await page.keyboard.press("0");
    assert.equal(await page.$eval("dialog output", (element) => element.textContent), "100%");
    await page.keyboard.down("Shift");
    await page.keyboard.press("Tab");
    await page.keyboard.up("Shift");
    assert.ok(await page.evaluate(() => document.activeElement.closest("dialog") !== null));
    await page.keyboard.press("Escape");
    await page.waitForFunction(() => !document.querySelector("dialog").open);
    assert.equal(await page.$eval(".diagram-expand", (element) => element === document.activeElement), true);
    assert.ok(await page.$eval(".mermaid", (element) => element.scrollWidth > element.clientWidth));
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= 390));
    await page.emulateMediaType("print");
    assert.equal(await page.$eval(".diagram-expand", (element) => getComputedStyle(element).display), "none");
    await page.emulateMediaType("screen");
    const documents = fixtures();
    const renderer = createBookRenderer(documents);
    await page.setContent(`<html><head><style>${styles("")}</style></head><body>${renderer.render(documents[0])}${diagramDialog}</body></html>`);
    await page.addScriptTag({ content: await fs.readFile(path.join(root, "node_modules", "mermaid", "dist", "mermaid.min.js"), "utf8") });
    const { modules } = await collectBook();
    const manuscript = [
      ...modules.flatMap((module) => [module, ...module.chapters]),
      ...await Promise.all(appendixPaths.map(async (file) => ({
        id: path.basename(file), source: await fs.readFile(file, "utf8"),
      }))),
    ];
    const diagrams = manuscript.flatMap((document) =>
      [...document.source.matchAll(/```mermaid\r?\n([\s\S]*?)```/g)].map((match, index) => ({
        label: `${document.id}, diagram ${index + 1}`, source: match[1],
      })));
    await page.evaluate(async (diagrams) => {
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });
      for (const diagram of diagrams) {
        try {
          await mermaid.parse(diagram.source);
        } catch (error) {
          throw new Error(`${diagram.label}: ${error.message || error.str || JSON.stringify(error)}`);
        }
      }
    }, diagrams);
    await page.evaluate(async () => {
      mermaid.initialize({ startOnLoad: false, securityLevel: "strict" });
      await mermaid.run();
    });
    assert.equal(await page.$$eval(".diagram svg", (diagrams) => diagrams.length), 1);
    assert.equal(await page.$eval(".mermaid", (element) => element.getAttribute("aria-label")), "Figure 1.1: Overview");
    await page.evaluate(diagramControls);
    await page.click(".diagram-expand");
    assert.ok(await page.$eval("dialog", (dialog) => dialog.open));
    assert.equal(await page.$eval("dialog", (dialog) => dialog.querySelectorAll("svg").length), 1);
    console.log("Actual Mermaid rendering, mobile scrolling, modal keyboard controls, zoom, focus restoration, SVG IDs, and print checks passed.");
  } finally {
    await browser.close();
  }
}

if (process.argv[2] === "browser") await browserTests();
else await rendererTests();
