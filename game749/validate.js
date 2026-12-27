const { start, nodes, characters, chapters } = require("./story.js");
const graph = new Map();
const incoming = new Set();
const errors = [];

for (const node of nodes) {
  const { id, chapter, step, title, text, speaker, choices } = node;
  if (!id || graph.has(id)) errors.push(`Missing or duplicate id: ${id}`);
  graph.set(id, node);
  if (!title || !text || !speaker || !Number.isInteger(step) ||
      step < 1 || !(step <= chapters[chapter]?.steps)) {
    errors.push(`${id}: invalid scene metadata`);
  }
  if (!Array.isArray(choices) || choices.length !== 2) {
    errors.push(`${id}: expected two choices`);
    continue;
  }
  for (const { label, effects, next } of choices) {
    if (!label || !effects || Object.keys(effects.affinity || {}).some(name => !characters.includes(name))) {
      errors.push(`${id}: invalid choice or character`);
    }
    incoming.add(next);
  }
}

if (!graph.has(start)) errors.push(`Unknown start: ${start}`);
for (const target of incoming) {
  if (!graph.has(target)) errors.push(`Unknown target: ${target}`);
}
const pending = [start];
const seen = new Set();
while (pending.length) {
  const id = pending.pop();
  if (seen.has(id) || !graph.has(id)) continue;
  seen.add(id);
  const { choices } = graph.get(id);
  if (Array.isArray(choices)) pending.push(...choices.map(choice => choice.next));
}
for (const id of graph.keys()) {
  if (id !== start && !incoming.has(id)) errors.push(`Orphan: ${id}`);
  if (!seen.has(id)) errors.push(`Unreachable: ${id}`);
}
if (errors.length) {
  console.error(errors.join("\n"));
  process.exitCode = 1;
} else {
  console.log(`OK: ${seen.size} reachable nodes, ${nodes.length * 2} valid links, no orphans.`);
}
