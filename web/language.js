"use strict";

const Language = (() => {
  const originals = new WeakMap();
  const attributes = new WeakMap();
  let english = {};
  let active = "zh";
  try {
    const saved = localStorage.getItem("cep-language");
    active = ["zh", "en"].includes(saved) ? saved : (navigator.language.startsWith("zh") ? "zh" : "en");
  } catch { /* Private browsing can disable preference storage. */ }

  async function load() {
    const res = await fetch("/terms.en.json");
    if (!res.ok) throw new Error("The English display terms could not be loaded.");
    english = await res.json();
  }

  function translate(value, lang = active) {
    const raw = String(value ?? "");
    if (lang !== "en" || !raw.trim()) return raw;
    const s = raw.trim();
    if (Object.hasOwn(english, s)) return raw.replace(s, () => english[s]);
    if (/^[\d.a-zA-Z;附录方法学\s-]+$/.test(s) && s.includes("附录"))
      return s.replace(/(?:方法学)?附录\s*([A-Z])/g,"Appendix $1").replaceAll(";",", ");
    const prefix = s.match(/^((?:[IF]\d{2}|\d+[a-z]|\d+\.)\s*[:：]?\s*)([\u3400-\u9fff].*)$/u);
    if (prefix) return prefix[1].replace("：", ": ") + translate(prefix[2], lang);
    if (/^F\d{2}(?:(?:或|和)F\d{2})+$/.test(s)) return s.replaceAll("或"," or ").replaceAll("和"," and ");
    if (s.startsWith("比较条件存在已确认冲突："))
      return "Confirmed conflict in " + translate(s.split("：")[1], lang);
    const missing = s.match(/^(\d+)项必要信息缺失或待核实。$/);
    if (missing) return missing[1] + " required inputs are missing or unconfirmed.";
    const totals = s.match(/^确定性信息 (\d+) 类 · 条件信息 (\d+) 类 · (.+)$/);
    if (totals) return totals[1] + " fixed items · " + totals[2] + " conditional items · " + totals[3];
    for (const [suffix, label] of [["适用性", " applicability"], ["判定依据"," rationale"], ["信息状态"," availability"], ["来源"," source"], ["相容性"," compatibility"]]) {
      if (s.endsWith(suffix) && Object.hasOwn(english, s.slice(0,-suffix.length)))
        return english[s.slice(0,-suffix.length)] + label;
    }
    if (s.includes(" · ")) return s.split(" · ").map(x => translate(x,lang)).join(" · ");
    if (s.includes("、")) return s.split("、").map(x => translate(x,lang)).join(", ");
    return raw;
  }

  function render(root = document.body) {
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) {
      const node = walker.currentNode;
      if (node.parentElement.closest("script, style, textarea, [data-verbatim]")) continue;
      const previous = originals.get(node);
      const source = previous && previous.display === node.nodeValue ? previous.source : node.nodeValue;
      const display = translate(source);
      if (node.nodeValue !== display) node.nodeValue = display;
      originals.set(node, {source, display});
    }
    for (const node of root.querySelectorAll("[placeholder],[aria-label],[title]")) {
      const record = attributes.get(node) || {};
      for (const key of ["placeholder","aria-label","title"]) {
        if (!node.hasAttribute(key)) continue;
        const source = record[key] ?? node.getAttribute(key);
        record[key] = source;
        node.setAttribute(key,translate(source));
      }
      attributes.set(node,record);
    }
    document.documentElement.lang = active === "en" ? "en" : "zh-CN";
    document.title = translate("建筑减碳信息准备") + " · Carbon Evidence Pathway";
    document.querySelectorAll("[data-language]").forEach(b => b.setAttribute("aria-pressed", String(b.dataset.language===active)));
  }

  function set(lang) {
    if (!["zh","en"].includes(lang)) return;
    active = lang;
    try { localStorage.setItem("cep-language",lang); } catch { /* Session-only preference. */ }
    render();
  }
  return {load, render, set, translate, get current() { return active; }};
})();

