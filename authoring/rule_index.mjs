// Use the same pinned TypeScript parser as the rule checker. Resolve actual
// symbols so "player.value" cannot be mistaken for "world.value". This process
// only reads the sources on stdin, and never evaluates game code.
import { readFileSync } from "node:fs";
import { API } from "typescript/unstable/sync";
import { createVirtualFileSystem } from "typescript/unstable/fs";
import { SyntaxKind as K, NodeFlags } from "typescript/unstable/ast";

const input = JSON.parse(readFileSync(0, "utf8"));
const root = process.cwd().replaceAll("\\", "/") + "/index/";
const config = root + "tsconfig.json";
const files = {}, paths = new Map();
for (const [file, text] of Object.entries(input)) {
  const virtual = root + (file === "engine.d.ts" ? file : paths.size + ".ts");
  files[virtual] = text;
  paths.set(virtual, file);
}
files[config] = JSON.stringify({
  compilerOptions: { noLib: true, noEmit: true, types: [] },
  files: [...paths.keys()],
});

const kinds = {
  World: {
    value: ["reads", "value"], set: ["writes", "value"],
    sound: ["plays", "sound"], soundAt: ["plays", "sound"],
    music: ["plays", "sound"], ambience: ["plays", "sound"],
    body: ["uses", "body"], remove: ["removes", "body"],
    touching: ["tests", "body", 2], player: ["uses", "player"], view: ["uses", "view"],
    motor: ["drives", "joint"], ballMotor: ["drives", "joint"],
    report: ["reports", "outcome"], effect: ["emits", "effect"],
    button: ["draws", "control"], textField: ["draws", "control"],
  },
  Player: Object.fromEntries(["held","pressed","released","value"].map(k => [k,["reads","action"]])),
  Body: { touching: ["tests","body"] },
};
function literal(node) {
  if ([K.NumericLiteral, K.StringLiteral, K.NoSubstitutionTemplateLiteral].includes(node?.kind)) {
    return node.text;
  }
}
function callee(call) {
  const e = call.expression;
  if (e.kind === K.Identifier) return e;
  if (e.kind === K.PropertyAccessExpression) return e.name;
}

function index(project) {
  const identifiers = [], owners = [], top = [], calls = [], aliases = [];
  const defs = [], links = [], dynamic = [], strings = [];
  function at(node) {
    const file = node.getSourceFile();
    const pos = file.getLineAndCharacterOfPosition(node.getStart());
    return { file: paths.get(file.fileName), line: pos.line+1, column: pos.character+1 };
  }
  function endLine(node) {
    return node.getSourceFile().getLineAndCharacterOfPosition(node.getEnd()).line+1;
  }
  function visit(n, owner, topLevel = false) {
    if (n.kind === K.TypeQuery) return; // A type like typeof stops does not read the value.
    if (n.kind === K.Identifier) {
      identifiers.push(n);
      owners.push(owner);
    }
    // Keep literal fragments separate from dependency edges. A button can
    // assemble text in helpers, or take an entirely different runtime path.
    if ([K.StringLiteral, K.NoSubstitutionTemplateLiteral, K.TemplateHead,
         K.TemplateMiddle, K.TemplateTail].includes(n.kind) && n.text?.trim()) {
      // Keep top-level literal searches anchored to their file as before.
      const site = at(n);
      const scope = owner.startsWith("const:") ? "file:" + site.file : owner;
      strings.push({owner:scope, text:n.text, ...site});
    }
    if (topLevel && n.kind === K.FunctionDeclaration && n.name) {
      owner = "function:" + n.name.text;
      top.push([owner,n.name,endLine(n)]);
    }
    if (n.kind === K.VariableDeclaration && n.name.kind === K.Identifier && n.initializer) {
      let init = n.initializer;
      while ([K.ParenthesizedExpression, K.AsExpression, K.TypeAssertionExpression,
              K.NonNullExpression, K.SatisfiesExpression].includes(init.kind)) init = init.expression;
      const fn = init.kind === K.ArrowFunction || init.kind === K.FunctionExpression;
      if (topLevel && (fn || (n.parent.flags & NodeFlags.Constant) === NodeFlags.Const)) {
        owner = (fn ? "function:" : "const:") + n.name.text;
        top.push([owner,n.name,endLine(n)]);
      }
      // A common accessor is const read = key => w.value(key).
      if (init.kind === K.ArrowFunction && init.body.kind === K.CallExpression &&
          init.parameters.length === 1 && init.body.arguments[0]?.kind === K.Identifier &&
          init.body.arguments[0].text === init.parameters[0].name.text) {
        aliases.push([n.name, init.body]);
      }
    }
    if (n.kind === K.CallExpression) {
      const fn = callee(n);
      if (topLevel && fn?.text === "rule" && literal(n.arguments[0]) !== undefined) {
        owner = "rule:" + literal(n.arguments[0]);
        defs.push({key: owner,...at(n),endLine:endLine(n)});
      } else if (fn) {
        calls.push([owner,n,fn]);
      }
    }
    const propagate = topLevel && [K.VariableStatement,K.VariableDeclarationList,
      K.ExpressionStatement].includes(n.kind);
    n.forEachChild(child => visit(child, owner, propagate));
  }
  for (const [path, name] of paths) {
    if (name === "engine.d.ts") continue;
    const source = project.program.getSourceFile(path);
    for (const statement of source.statements) visit(statement, "file:" + name, true);
  }
  const symbols = project.checker.getSymbolAtLocation(identifiers);
  const byNode = new Map(identifiers.map((n,i) => [n,symbols[i]]));
  const declarations = new Map(), constants = new Map(), forwards = new Map();
  function apiMethod(identifier) {
    const s = byNode.get(identifier);
    const type = kinds[s?.getParent()?.name];
    if (type && Object.hasOwn(type,s.name)) return type[s.name];
  }
  for (const [key,node,endLine] of top) {
    defs.push({key,...at(node),endLine});
    const sym = byNode.get(node);
    if (!sym) continue;
    if (key.startsWith("const:")) constants.set(sym.id,{key,node});
    else declarations.set(sym.id,key);
  }
  const forwarded = new Set();
  for (const [name,call] of aliases) {
    const method = apiMethod(callee(call));
    const sym = byNode.get(name);
    if (sym && method && method[0] === "reads") {
      forwards.set(sym.id,method);
      forwarded.add(call);
    }
  }
  for (const [from,call,fn] of calls) {
    if (forwarded.has(call)) continue;
    const sym = byNode.get(fn);
    const target = declarations.get(sym?.id);
    if (target) links.push({from,relation:"calls",to:target,...at(call)});
    const spec = forwards.get(sym?.id) ?? apiMethod(fn);
    if (!spec) continue;
    const [relation,kind,arity=1] = spec;
    for (const arg of call.arguments.slice(0,arity)) {
      if (arg.kind === K.NullKeyword) continue;
      const key = literal(arg);
      if (key !== undefined) links.push({from,relation,to:kind+":"+key,method:fn.text,...at(call)});
      else dynamic.push({from,relation,kind,expression:arg.getText().slice(0,100),...at(call)});
    }
  }
  for (const [i,node] of identifiers.entries()) {
    // In {stops} the identifier names a property. Resolve its value separately.
    const sym = constants.size && node.parent.kind === K.ShorthandPropertyAssignment
      ? project.checker.getShorthandAssignmentValueSymbol(node.parent) : symbols[i];
    const target = constants.get(sym?.id);
    if (target && node !== target.node) {
      links.push({from:owners[i],relation:"reads",to:target.key,...at(node)});
    }
  }
  return {defs,links,dynamic,strings};
}

const api = new API({ fs:createVirtualFileSystem(files) });
try {
  const snapshot = api.updateSnapshot({ openProjects:[config] });
  const result = index(snapshot.getProject(config));
  process.stdout.write(JSON.stringify(result));
  snapshot.dispose();
} finally {
  api.close();
}
