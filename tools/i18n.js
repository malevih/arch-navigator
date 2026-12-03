// Строки с кириллицей в JS: поиск и замена на перевод.
// Вход (stdin): {"mode":"extract"|"apply","dict":{...},"files":[{"name","code","kind":"block"|"expr"}]}
// Выход (stdout): extract → ["строка", ...]; apply → {"files":[код...],"missing":["строка", ...]}
const acorn = require("acorn");

const CYR = /[А-Яа-яЁёІіЇїЄєҐґ]/;
const input = JSON.parse(require("fs").readFileSync(0, "utf8"));

function parse(code, kind) {
  const prefix = kind === "expr" ? "x=" : "{";
  const suffix = kind === "expr" ? "" : "\n}";
  const comments = [];
  const ast = acorn.parse(prefix + code + suffix, { ecmaVersion: "latest", onComment: comments });
  return { ast, shift: prefix.length, comments };
}

function strings(ast) {
  const found = [];
  (function walk(n) {
    if (!n || typeof n.type !== "string") return;
    if (n.type === "Literal" && typeof n.value === "string" && CYR.test(n.value))
      found.push({ s: n.start, e: n.end, kind: "lit", key: n.value, quote: n.raw[0] });
    // регулярные выражения с кириллицей: ключ — исходный текст целиком, /…/флаги
    if (n.type === "Literal" && n.regex && CYR.test(n.raw))
      found.push({ s: n.start, e: n.end, kind: "re", key: n.raw });
    if (n.type === "TemplateElement" && CYR.test(n.value.raw))
      found.push({ s: n.start, e: n.end, kind: "tpl", key: n.value.raw });
    for (const k in n) {
      if (k === "loc") continue;
      const v = n[k];
      if (Array.isArray(v)) v.forEach(walk);
      else if (v && typeof v.type === "string") walk(v);
    }
  })(ast);
  return found.sort((a, b) => a.s - b.s);
}

function escape(text, item) {
  if (item.kind === "re") return text;
  if (item.kind === "tpl") return text.replace(/\\/g, "\\\\").replace(/`/g, "\\`").replace(/\$\{/g, "\\${");
  const q = item.quote;
  return q + text.replace(/\\/g, "\\\\").replace(new RegExp(q, "g"), "\\" + q).replace(/\n/g, "\\n") + q;
}

if (input.mode === "extract") {
  const all = new Set();
  for (const f of input.files) strings(parse(f.code, f.kind).ast).forEach((x) => all.add(x.key));
  process.stdout.write(JSON.stringify([...all]));
} else {
  const dict = input.dict, code = dict["@code"] || {}, missing = new Set(), out = [];
  for (const f of input.files) {
    const { ast, shift, comments } = parse(f.code, f.kind);
    let src = f.code;
    // строки без кириллицы, которые зависят от языка (например, "ru-RU")
    const extra = [];
    (function walk(n) {
      if (!n || typeof n.type !== "string") return;
      if (n.type === "Literal" && typeof n.value === "string" && code[n.value] !== undefined)
        extra.push({ s: n.start, e: n.end, kind: "lit", key: n.value, quote: n.raw[0], code: true });
      for (const k in n) { if (k === "loc") continue; const v = n[k];
        if (Array.isArray(v)) v.forEach(walk); else if (v && typeof v.type === "string") walk(v); }
    })(ast);
    // русские комментарии в переведённых версиях не нужны
    const drop = comments.filter((c) => CYR.test(c.value)).map((c) => ({ s: c.start, e: c.end, kind: "drop" }));
    const items = strings(ast).concat(extra, drop).sort((a, b) => b.s - a.s);
    for (const it of items) {
      if (it.kind === "drop") { src = src.slice(0, it.s - shift) + src.slice(it.e - shift); continue; }
      const t = it.code ? code[it.key] : dict[it.key];
      if (t === undefined) { missing.add(it.key); continue; }
      const s = it.s - shift, e = it.e - shift;
      src = src.slice(0, s) + escape(t, it) + src.slice(e);
    }
    out.push(src);
  }
  process.stdout.write(JSON.stringify({ files: out, missing: [...missing] }));
}
