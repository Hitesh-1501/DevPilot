import type { ReactNode } from "react";

const INLINE_PATTERN = /(`[^`]+`|https?:\/\/[^\s)]+)/g;

function inlineContent(value: string): ReactNode[] {
  return value.split(INLINE_PATTERN).map((part, index) => {
    if (part.startsWith("`") && part.endsWith("`")) return <code key={index}>{part.slice(1, -1)}</code>;
    if (/^https?:\/\//.test(part)) return <a key={index} href={part} target="_blank" rel="noreferrer">{part}</a>;
    return part;
  });
}

export function IssueMarkdown({ value }: { value: string }) {
  const lines = value.replace(/\r\n/g, "\n").split("\n");
  const output: ReactNode[] = [];
  let list: ReactNode[] = [];

  const flushList = () => {
    if (!list.length) return;
    output.push(<ul key={`list-${output.length}`}>{list}</ul>);
    list = [];
  };

  lines.forEach((line, index) => {
    const task = line.match(/^\s*[-*]\s+\[([ xX])\]\s+(.*)$/);
    const bullet = line.match(/^\s*[-*]\s+(.*)$/);
    const heading = line.match(/^(#{1,4})\s+(.*)$/);

    if (task) {
      list.push(<li className="issue-markdown__task" key={index}><input type="checkbox" checked={task[1].toLowerCase() === "x"} readOnly aria-label={task[1].toLowerCase() === "x" ? "Completed" : "Not completed"} /> <span>{inlineContent(task[2])}</span></li>);
    } else if (bullet) {
      list.push(<li key={index}>{inlineContent(bullet[1])}</li>);
    } else {
      flushList();
      if (!line.trim()) return;
      if (heading) {
        const level = Math.min(4, heading[1].length);
        const content = inlineContent(heading[2]);
        if (level === 1) output.push(<h3 key={index}>{content}</h3>);
        else if (level === 2) output.push(<h3 key={index}>{content}</h3>);
        else output.push(<h4 key={index}>{content}</h4>);
      } else {
        output.push(<p key={index}>{inlineContent(line)}</p>);
      }
    }
  });
  flushList();

  return <div className="issue-markdown">{output}</div>;
}
