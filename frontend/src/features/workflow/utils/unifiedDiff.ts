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
    if (text.startsWith("diff --git ")) inHunk = false;
    if (!inHunk) {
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

/** Structural display check only; never a replacement for backend validation. */
export function inspectFilePatch(patch: string | null, path: string, action: string) {
  const invalid = (reason: string) => ({ valid: false, reason, added: 0, removed: 0, oldPath: "", newPath: "" });
  if (!patch) return invalid("No unified patch was saved for this file.");
  const source = patch.split(/\r?\n/);
  if (source.at(-1) === "") source.pop();
  const oldIndex = source.findIndex((line) => line.startsWith("--- "));
  if (oldIndex < 0 || !source[oldIndex + 1]?.startsWith("+++ ")) return invalid("The saved patch is missing file headers.");
  const oldPath = source[oldIndex].slice(4);
  const newPath = source[oldIndex + 1].slice(4);
  // Legacy create patches used a/path with a zero-length original hunk.
  if (oldPath !== `a/${path}` && !(action === "create" && oldPath === "/dev/null")) return invalid("The original patch path does not match this file.");
  if (newPath !== (action === "delete" ? "/dev/null" : `b/${path}`)) return invalid("The proposed patch path does not match this file.");
  let oldLeft = 0, newLeft = 0, hunks = 0, added = 0, removed = 0;
  for (const line of source.slice(oldIndex + 2)) {
    const hunk = /^@@ -(\d+)(?:,(\d+))? \+(\d+)(?:,(\d+))? @@/.exec(line);
    if (hunk) {
      if (oldLeft || newLeft) return invalid("The saved patch hunk is incomplete.");
      oldLeft = Number(hunk[2] ?? 1);
      newLeft = Number(hunk[4] ?? 1);
      if (action === "create" && oldLeft !== 0 || action === "delete" && newLeft !== 0) return invalid("The hunk baseline contradicts the saved file action.");
      hunks++;
      continue;
    }
    if (line === "\\ No newline at end of file") continue;
    if (!hunks) return invalid("The saved patch has content outside a hunk.");
    if (line.startsWith("+")) { newLeft--; added++; }
    else if (line.startsWith("-")) { oldLeft--; removed++; }
    else if (line.startsWith(" ")) { oldLeft--; newLeft--; }
    else return invalid("The saved patch contains an unsupported diff line.");
    if (oldLeft < 0 || newLeft < 0) return invalid("The saved patch hunk counts are inconsistent.");
  }
  if (!hunks || oldLeft || newLeft) return invalid("The saved patch hunk is missing or incomplete.");
  if ((action === "create" && removed) || (action === "delete" && added)) return invalid("The patch lines contradict the saved file action.");
  return { valid: true, reason: "", added, removed, oldPath, newPath };
}
