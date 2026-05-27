import { useMemo, useState } from "react";
import { Check, Copy, Play, Layout } from "lucide-react";
import { Prism as SyntaxHighlighter } from "react-syntax-highlighter";
import { atomDark } from "react-syntax-highlighter/dist/esm/styles/prism";

type Props = {
  code: string;
  language?: string;
  withLineNumbers?: boolean;
  onExecute?: (code: string, language: string) => void;
};

export function CodeBlock({ code, language = "text", withLineNumbers = true, onExecute }: Props) {
  const [copied, setCopied] = useState(false);
  const lang = language.toLowerCase();
  const label = useMemo(() => language[0].toUpperCase() + language.slice(1), [language]);

  const canExecute = ["python", "javascript", "js", "html"].includes(lang);

  const onCopy = async () => {
    await navigator.clipboard.writeText(code);
    setCopied(true);
    setTimeout(() => setCopied(false), 1200);
  };

  return (
    <div className="my-3 overflow-hidden rounded-xl border border-white/15 bg-[#0d111d] shadow-lg">
      <div className="flex items-center justify-between border-b border-white/10 px-3 py-2">
        <span className="rounded-md bg-indigo-400/20 px-2 py-1 text-xs font-medium text-indigo-200">
          {label}
        </span>
        <div className="flex items-center gap-2">
          {canExecute && onExecute && (
            <button
              onClick={() => onExecute(code, language)}
              className="inline-flex items-center gap-1 rounded-md border border-cyan-400/30 bg-cyan-400/10 px-2 py-1 text-xs text-cyan-300 transition hover:bg-cyan-400/20"
            >
              {lang === "html" ? <Layout size={14} /> : <Play size={14} />}
              {lang === "html" ? "Preview" : "Run"}
            </button>
          )}
          <button
            aria-label="Copy code"
            onClick={onCopy}
            className="inline-flex items-center gap-1 rounded-md border border-white/20 px-2 py-1 text-xs text-white/90 transition hover:bg-white/10"
          >
            {copied ? <Check size={14} className="text-emerald-300" /> : <Copy size={14} />}
            {copied ? "Copied" : "Copy"}
          </button>
        </div>
      </div>
      <div className="max-h-[380px] overflow-auto">
        <SyntaxHighlighter
          language={language}
          style={atomDark}
          showLineNumbers={withLineNumbers}
          customStyle={{ margin: 0, padding: "14px", background: "transparent" }}
        >
          {code}
        </SyntaxHighlighter>
      </div>
    </div>
  );
}
