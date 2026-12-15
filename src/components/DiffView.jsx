import { diffChars } from "diff";

function tokens(text) {
  return String(text).split(/(\n|\t| )/);
}

function Marked({ text }) {
  return tokens(text).map((token, index) => {
    if (token === " ") return <span key={index} className="text-amber-300/90">·</span>;
    if (token === "\t") return <span key={index} className="text-amber-300/90">→</span>;
    if (token === "\n") return <span key={index} className="text-sky-300/90">↵{"\n"}</span>;
    return <span key={index}>{token}</span>;
  });
}

export function VisibleText({ text, className = "" }) {
  const value = String(text ?? "");
  return (
    <pre className={`whitespace-pre-wrap break-words font-mono text-[12.5px] leading-5 ${className}`}>
      {value === "" ? <span className="text-slate-500">empty</span> : <Marked text={value} />}
    </pre>
  );
}

export function matchPercent(expected, actual) {
  if (expected === actual) return 100;
  const parts = diffChars(String(expected), String(actual));
  let same = 0;
  for (const part of parts) {
    if (!part.added && !part.removed) same += part.value.length;
  }
  const denom = Math.max(String(expected).length, String(actual).length, 1);
  return Math.round((same / denom) * 1000) / 10;
}

export function InlineDiff({ expected, actual }) {
  const parts = diffChars(String(expected), String(actual));
  return (
    <pre className="whitespace-pre-wrap break-words font-mono text-[12.5px] leading-5">
      {parts.map((part, index) => {
        const tone = part.added
          ? "rounded-sm bg-amber-400/20 text-amber-100"
          : part.removed
            ? "rounded-sm bg-rose-400/20 text-rose-100 line-through decoration-rose-200/70"
            : "";
        return (
          <span key={index} className={tone}>
            <Marked text={part.value} />
          </span>
        );
      })}
    </pre>
  );
}
