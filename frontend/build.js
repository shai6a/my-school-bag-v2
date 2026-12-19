// Zero-dependency build: compiles the React+TypeScript sources with the TypeScript
// compiler and bundles them with React's production CommonJS builds into dist/assets/app.js.
// Usage: node build.js   (set NODE_PATH to a node_modules containing react, react-dom, scheduler, typescript)
const fs = require("fs"), path = require("path");
const ts = require("typescript");
const SRC = path.join(__dirname, "src"), DIST = path.join(__dirname, "dist");
const modules = new Map(); // id -> code
let nextId = 0; const ids = new Map();

function resolveFrom(spec, fromDir) {
  if (spec.startsWith(".")) {
    for (const ext of ["", ".ts", ".tsx", ".js"]) {
      const p = path.resolve(fromDir, spec + ext);
      if (fs.existsSync(p) && fs.statSync(p).isFile()) return p;
    }
    throw new Error(`cannot resolve ${spec} from ${fromDir}`);
  }
  return require.resolve(spec, { paths: [fromDir, ...(process.env.NODE_PATH || "").split(path.delimiter)] });
}
function add(file) {
  if (ids.has(file)) return ids.get(file);
  const id = nextId++; ids.set(file, id);
  let code = fs.readFileSync(file, "utf8");
  if (/\.tsx?$/.test(file)) {
    code = ts.transpileModule(code, { compilerOptions: { module: ts.ModuleKind.CommonJS, target: ts.ScriptTarget.ES2020,
      jsx: ts.JsxEmit.ReactJSX, esModuleInterop: true } }).outputText;
  }
  code = code.replace(/process\.env\.NODE_ENV/g, '"production"');
  const dir = path.dirname(file); const map = {};
  code = code.replace(/require\((['"])([^'"]+)\1\)/g, (m, q, spec) => {
    const r = resolveFrom(spec, dir);
    if (/\.development\.js$/.test(r)) return "undefined"; // dead branch in production
    map[spec] = add(r); return `__req(${map[spec]})`;
  });
  modules.set(id, code);
  return id;
}
const entry = add(path.join(SRC, "main.tsx"));
let out = `(function(){var process={env:{NODE_ENV:"production"}};var __defs={},__cache={};
function __req(i){if(__cache[i])return __cache[i].exports;var m=__cache[i]={exports:{}};__defs[i](m,m.exports);return m.exports}\n`;
for (const [id, code] of modules) out += `__defs[${id}]=function(module,exports){${code}\n};\n`;
out += `__req(${entry});})();\n`;
fs.rmSync(DIST, { recursive: true, force: true });
fs.mkdirSync(path.join(DIST, "assets"), { recursive: true });
fs.writeFileSync(path.join(DIST, "assets", "app.js"), out);
fs.copyFileSync(path.join(SRC, "styles.css"), path.join(DIST, "assets", "styles.css"));
fs.cpSync(path.join(__dirname, "public"), DIST, { recursive: true });
console.log(`built ${modules.size} modules, app.js ${(out.length / 1024).toFixed(0)} KB`);
