export type DiffLine = {
  kind: "header" | "hunk" | "context" | "add" | "delete" | "notice";
  text: string;
  oldNumber: number | null;
  newNumber: number | null;
};

export function parseUnifiedDiff(patch: string | null): DiffLine[] {
  if (!patch) return [];
  const source = patch.split(/\r?\n/);
  if (source.at(-1) === "") source.pop();
  let oldNumber = 0;
  let newNumber = 0;
  let inHunk = false;
  return source.map((text) => {
    const hunk = /^@@ -(\d+)(?:,\d+)? \+(\d+)(?:,\d+)? @@/.exec(text);
    if (hunk) {
      oldNumber = Number(hunk[1]);
      newNumber = Number(hunk[2]);
      inHunk = true;
      return { kind: "hunk", text, oldNumber: null, newNumber: null };
    }
    if (!inHunk || text.startsWith("--- ") || text.startsWith("+++ ")) {
      return { kind: "header", text, oldNumber: null, newNumber: null };
    }
    if (text.startsWith("\\ No newline")) {
      return { kind: "notice", text, oldNumber: null, newNumber: null };
    }
    if (text.startsWith("+")) return { kind: "add", text, oldNumber: null, newNumber: newNumber++ };
    if (text.startsWith("-")) return { kind: "delete", text, oldNumber: oldNumber++, newNumber: null };
    if (text.startsWith(" ")) return { kind: "context", text, oldNumber: oldNumber++, newNumber: newNumber++ };
    return { kind: "notice", text, oldNumber: null, newNumber: null };
  });
}

export function diffCounts(patch: string | null) {
  const lines = parseUnifiedDiff(patch);
  return {
    added: lines.filter((line) => line.kind === "add").length,
    removed: lines.filter((line) => line.kind === "delete").length,
  };
}
