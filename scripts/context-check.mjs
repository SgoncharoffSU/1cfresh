import fs from "node:fs";
import path from "node:path";

const root = path.resolve(import.meta.dirname, "..");

const budgets = new Map([
  ["AGENTS.md", 120],
  ["docs/CURRENT_TASK.md", 100],
  ["docs/PROJECT_STATE.md", 220],
  ["docs/DECISIONS.md", 180],
  ["docs/KNOWN_ISSUES.md", 180],
  ["docs/TASKS.md", 120],
  ["NEW_CHAT.md", 80],
]);

const errors = [];

for (const [relative, maxLines] of budgets) {
  const full = path.join(root, relative);
  if (!fs.existsSync(full)) {
    errors.push(`missing: ${relative}`);
    continue;
  }

  const lines = fs.readFileSync(full, "utf8").split(/\r?\n/).length;
  if (lines > maxLines) {
    errors.push(`${relative}: ${lines} lines, target <= ${maxLines}`);
  }
}

const taskPath = path.join(root, "docs/CURRENT_TASK.md");
if (fs.existsSync(taskPath)) {
  const task = fs.readFileSync(taskPath, "utf8");
  for (const heading of ["## Цель", "## Текущее состояние", "## Следующий шаг", "## Критические ограничения"]) {
    if (!task.includes(heading)) errors.push(`docs/CURRENT_TASK.md: missing "${heading}"`);
  }
}

if (errors.length) {
  console.error("Context check failed:");
  errors.forEach((error) => console.error(`- ${error}`));
  process.exit(1);
}

console.log("Context check OK.");
for (const [relative, maxLines] of budgets) {
  const lines = fs.readFileSync(path.join(root, relative), "utf8").split(/\r?\n/).length;
  console.log(`- ${relative}: ${lines}/${maxLines} lines`);
}
