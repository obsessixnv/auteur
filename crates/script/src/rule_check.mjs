// Parse exactly the JavaScript that will enter V8, including shared files.
// This is a conservative authoring check, not an isolation boundary for
// untrusted code. Keep the TypeScript 7 preview API confined to this file.
import { readFileSync } from "node:fs";
import { API } from "typescript/unstable/sync";
import { createVirtualFileSystem } from "typescript/unstable/fs";
import { SyntaxKind as K, NodeFlags } from "typescript/unstable/ast";

const dir = process.cwd().replaceAll("\\", "/") + "/rules/";
const config = dir + "tsconfig.json";
const files = {}, names = new Map();
const input = readFileSync(0);
let offset = 0;
function field() {
  const size = input.readUInt32LE(offset);
  offset += 4;
  const start = offset;
  offset += size;
  return input.toString("utf8", start, offset);
}
while (offset < input.length) {
  const path = dir + names.size + ".js";
  names.set(path, field());
  files[path] = field();
}
files[config] = JSON.stringify({
  compilerOptions: { noLib: true, noEmit: true, allowJs: true, types: [] },
  files: [...names.keys()],
});

function reject(node, detail) {
  const file = node.getSourceFile();
  const line = file.getLineAndCharacterOfPosition(node.getStart()).line + 1;
  const where = names.get(file.fileName) ?? file.fileName;
  throw Error(`${where}:${line}: ${detail} near '${node.getText().slice(0, 60)}'. State outside a rule is forbidden. Store it in world values.`);
}

function callable(node) {
  return node?.kind === K.ArrowFunction || node?.kind === K.FunctionExpression;
}

// Only data literals (frozen recursively at load), functions and direct
// rule registrations can outlive a call. No module initializers or factories
// returning a closure over a mutable counter.
function data(n) {
  if (!n) return false;
  switch (n.kind) {
    case K.NumericLiteral: case K.StringLiteral: case K.TrueKeyword:
    case K.FalseKeyword: case K.NullKeyword: case K.NoSubstitutionTemplateLiteral:
    case K.Identifier:
      return true;
    case K.ParenthesizedExpression: return data(n.expression);
    case K.PrefixUnaryExpression:
      return [K.PlusToken, K.MinusToken, K.ExclamationToken].includes(n.operator) && data(n.operand);
    case K.ArrayLiteralExpression: return n.elements.every(data);
    case K.ObjectLiteralExpression:
      return n.properties.every(p => p.kind === K.PropertyAssignment &&
        p.name.kind !== K.ComputedPropertyName && data(p.initializer));
    case K.BinaryExpression:
      return n.operatorToken.kind < K.FirstAssignment && data(n.left) && data(n.right);
    default: return false;
  }
}
const bindings = new Set();
const declarations = new Set();
function declare(s) {
  if (s.kind === K.VariableStatement) {
    if (!(s.declarationList.flags & NodeFlags.Const)) reject(s, "mutable outside state");
    for (const d of s.declarationList.declarations) {
      if (d.name.kind !== K.Identifier || !(data(d.initializer) || callable(d.initializer))) {
        reject(d, "only constant data and functions can live outside a rule");
      }
      bindings.add(d.name.text);
      declarations.add(d.name);
    }
    return;
  }
  if (s.kind === K.FunctionDeclaration && s.name) {
    bindings.add(s.name.text);
    declarations.add(s.name);
    return;
  }
  if (s.kind === K.EmptyStatement) return;
  if (s.kind === K.ExpressionStatement) {
    const e = s.expression;
    if (e.kind === K.StringLiteral && e.text === "use strict") return;
    if (e.kind === K.CallExpression && e.expression.kind === K.Identifier && e.expression.text === "rule") {
      const [name, run] = e.arguments;
      if (!name || !run) reject(s, "rule(name, run) needs a name and a function");
      if (e.arguments.length === 2 && name.kind === K.StringLiteral &&
          (callable(run) || run.kind === K.Identifier)) return;
    }
  }
  reject(s, "expected a direct rule declaration, helper function or constant");
}

const forbidden = new Set(["globalThis", "eval", "Function", "Reflect", "Proxy", "WebAssembly", "Atomics", "SharedArrayBuffer"]);
const mutators = new Set(["push", "pop", "shift", "unshift", "splice", "reverse", "sort", "fill", "copyWithin", "add", "delete", "clear", "set"]);
const shared = new Set(["rule", "Object", "Array", "Math", "Number", "String", "Map", "Set", "JSON", "RegExp", "Error", "Promise", "Symbol"]);
// A rig can declare a local 'turn' even when a different script defines
// a global helper with the same spelling. Resolve only ambiguous names in
// one checker call. Unknown references keep the conservative name check.
const localIds = new Map();
function identifyLocals(files, checker) {
  const locals = new Set(), candidates = [], names = new Set();
  function collect(n) {
    if ((n.kind === K.VariableDeclaration || n.kind === K.Parameter) &&
        n.name.kind === K.Identifier && bindings.has(n.name.text) && !declarations.has(n.name)) {
      locals.add(n.name);
      names.add(n.name.text);
    }
    if (n.kind === K.Identifier && bindings.has(n.text)) candidates.push(n);
    n.forEachChild(collect);
  }
  files.forEach(collect);
  if (!locals.size) return;
  const refs = candidates.filter(n => names.has(n.text));
  const symbols = checker.getSymbolAtLocation(refs);
  const ids = new Set(), globalIds = new Set();
  refs.forEach((n, i) => {
    if (!symbols[i]) return;
    if (locals.has(n)) ids.add(symbols[i].id);
    if (declarations.has(n)) globalIds.add(symbols[i].id);
  });
  refs.forEach((n, i) => {
    const id = symbols[i]?.id;
    if (ids.has(id) && !globalIds.has(id) && !shared.has(n.text)) localIds.set(n, id);
  });
}
function root(n) {
  while ([K.ElementAccessExpression, K.PropertyAccessExpression, K.ParenthesizedExpression].includes(n.kind)) n = n.expression;
  return n.kind === K.Identifier ? localIds.get(n) ?? n.text : undefined;
}
function check(n, aliases) {
  // Follow simple aliases of a shared array or record, including nested
  // fields. Reassigning a local copy of a primitive remains legal.
  if (callable(n) || n.kind === K.FunctionDeclaration || n.kind === K.Block) aliases = new Set(aliases);
  if (n.kind === K.VariableDeclaration && n.initializer && n.name.kind === K.Identifier) {
    const source = root(n.initializer);
    if (bindings.has(source) || shared.has(source) || aliases.has(source)) aliases.add(root(n.name));
    else aliases.delete(root(n.name));
  }
  if (n.kind === K.ThisKeyword || (n.kind === K.Identifier &&
      (forbidden.has(n.text) || n.text.startsWith("__") || n.text === "prototype" || n.text === "constructor"))) {
    reject(n, "global or persistent state is unavailable");
  }
  if (n.kind === K.AsyncKeyword || n.kind === K.AwaitExpression || n.kind === K.YieldExpression || n.asteriskToken) {
    reject(n, "rules and helpers must run synchronously");
  }
  let write, mutatingCall = false;
  if (n.kind === K.BinaryExpression && n.operatorToken.kind >= K.FirstAssignment &&
      n.operatorToken.kind <= K.LastAssignment) write = n.left;
  if (n.kind === K.PostfixUnaryExpression || (n.kind === K.PrefixUnaryExpression &&
      [K.PlusPlusToken, K.MinusMinusToken].includes(n.operator))) write = n.operand;
  if (n.kind === K.DeleteExpression) write = n.expression;
  if (n.kind === K.CallExpression && n.expression.kind === K.PropertyAccessExpression) {
    const method = n.expression.name.text;
    if (mutators.has(method)) { write = n.expression.expression; mutatingCall = true; }
    if (root(n.expression) === "Object" &&
        ["assign", "defineProperties", "defineProperty", "setPrototypeOf"].includes(method)) write = n.arguments[0];
  }
  if (write) {
    const name = root(write);
    if (bindings.has(name) || shared.has(name) ||
        ((mutatingCall || write.kind !== K.Identifier) && aliases.has(name))) reject(n, "write to outside state");
  }
  n.forEachChild(child => check(child, aliases));
}

const api = new API({ fs: createVirtualFileSystem(files) });
try {
  const snapshot = api.updateSnapshot({ openProjects: [config] });
  const project = snapshot.getProject(config);
  const sources = [...names.keys()].map(path => project.program.getSourceFile(path));
  for (const file of sources) file.statements.forEach(declare);
  identifyLocals(sources, project.checker);
  sources.forEach(file => check(file, new Set()));
  // Only parser-verified identifiers are returned. The host freezes these
  // objects before any callback can reach them, including through aliases.
  process.stdout.write([...bindings].join(","));
  snapshot.dispose();
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
} finally {
  api.close();
}
