import { motion } from "framer-motion";
import { ChatMessage } from "../types/chat";
import { cn } from "../lib/utils";
import { CodeBlock } from "./CodeBlock";
import { User, Cpu, FileText, AlertTriangle } from "lucide-react";
import ReactMarkdown from "react-markdown";
import remarkGfm from "remark-gfm";
import type { Components } from "react-markdown";

type Props = {
  message: ChatMessage;
  index: number;
  onExecute?: (code: string, language: string) => void;
};

const codeFence = /```(\w+)?\n([\s\S]*?)```/g;

// Markdown component overrides — styled to match the OmniMind aesthetic
const markdownComponents: Components = {
  // Headings
  h1: ({ children }) => (
    <h1 className="text-xl font-bold mt-4 mb-2 text-slate-900 dark:text-white tracking-tight">{children}</h1>
  ),
  h2: ({ children }) => (
    <h2 className="text-lg font-semibold mt-3 mb-1.5 text-slate-800 dark:text-white/90">{children}</h2>
  ),
  h3: ({ children }) => (
    <h3 className="text-base font-semibold mt-2 mb-1 text-slate-700 dark:text-white/80">{children}</h3>
  ),
  // Paragraphs
  p: ({ children }) => (
    <p className="leading-relaxed mb-2 last:mb-0">{children}</p>
  ),
  // Unordered lists
  ul: ({ children }) => (
    <ul className="my-2 space-y-1 pl-4 list-none">{children}</ul>
  ),
  li: ({ children, ...props }) => {
    // Detect ordered vs unordered from parent
    const isOrdered = (props as any).ordered;
    return (
      <li className="flex items-start gap-2 leading-relaxed">
        {!isOrdered && (
          <span className="mt-1.5 h-1.5 w-1.5 flex-shrink-0 rounded-full bg-cyan-500 dark:bg-cyan-400" />
        )}
        <span>{children}</span>
      </li>
    );
  },
  // Ordered lists
  ol: ({ children }) => (
    <ol className="my-2 space-y-1 pl-1 list-decimal list-inside">{children}</ol>
  ),
  // Bold
  strong: ({ children }) => (
    <strong className="font-semibold text-slate-900 dark:text-white">{children}</strong>
  ),
  // Italic
  em: ({ children }) => (
    <em className="italic text-slate-700 dark:text-slate-300">{children}</em>
  ),
  // Inline code
  code: ({ children, className }) => {
    // Block code is handled by the codeFence splitter above — this handles inline `code`
    const isBlock = className?.startsWith("language-");
    if (isBlock) {
      // Shouldn't reach here since we pre-split code blocks, but just in case
      return <code className={className}>{children}</code>;
    }
    return (
      <code
        className="px-1.5 py-0.5 rounded-md text-[13px] bg-black/10 dark:bg-white/10 text-cyan-700 dark:text-cyan-300 border border-black/5 dark:border-white/10"
        style={{ fontFamily: "var(--font-mono)" }}
      >
        {children}
      </code>
    );
  },
  // Blockquote
  blockquote: ({ children }) => (
    <blockquote className="my-2 pl-4 border-l-2 border-cyan-400/60 text-slate-600 dark:text-slate-400 italic">
      {children}
    </blockquote>
  ),
  // Horizontal rule
  hr: () => (
    <hr className="my-3 border-black/10 dark:border-white/10" />
  ),
  // Tables (GFM)
  table: ({ children }) => (
    <div className="my-3 overflow-x-auto rounded-xl border border-black/10 dark:border-white/10">
      <table className="w-full text-sm">{children}</table>
    </div>
  ),
  thead: ({ children }) => (
    <thead className="bg-black/5 dark:bg-white/5 text-slate-700 dark:text-white/70 uppercase text-[11px] tracking-widest">
      {children}
    </thead>
  ),
  tbody: ({ children }) => (
    <tbody className="divide-y divide-black/5 dark:divide-white/5">{children}</tbody>
  ),
  tr: ({ children }) => <tr className="hover:bg-black/5 dark:hover:bg-white/5 transition">{children}</tr>,
  th: ({ children }) => <th className="px-4 py-2 text-left font-semibold">{children}</th>,
  td: ({ children }) => <td className="px-4 py-2">{children}</td>,
  // Links
  a: ({ href, children }) => (
    <a
      href={href}
      target="_blank"
      rel="noopener noreferrer"
      className="text-cyan-600 dark:text-cyan-400 underline underline-offset-2 hover:text-cyan-700 dark:hover:text-cyan-300 transition"
    >
      {children}
    </a>
  ),
};

export function MessageBubble({ message, index, onExecute }: Props) {
  const isUser = message.role === "user";
  const parts: Array<{ type: "text" | "code"; value: string; lang?: string }> = [];
  let last = 0;
  for (const match of message.content.matchAll(codeFence)) {
    const whole = match[0];
    const lang = match[1] || "text";
    const code = match[2];
    const idx = match.index ?? 0;
    if (idx > last) parts.push({ type: "text", value: message.content.slice(last, idx) });
    parts.push({ type: "code", value: code, lang });
    last = idx + whole.length;
  }
  if (last < message.content.length) parts.push({ type: "text", value: message.content.slice(last) });
  if (!parts.length) parts.push({ type: "text", value: message.content });

  const imageAttachments = message.attachments?.filter(a => a.contentType.startsWith("image/")) ?? [];
  const fileAttachments = message.attachments?.filter(a => !a.contentType.startsWith("image/")) ?? [];

  return (
    <motion.article
      initial={{ opacity: 0, scale: 0.95, y: 20 }}
      animate={{ opacity: 1, scale: 1, y: 0 }}
      transition={{ duration: 0.4, type: "spring", stiffness: 150, damping: 20 }}
      className={cn("group flex w-full items-end gap-2 sm:gap-3", isUser ? "justify-end flex-row-reverse" : "justify-start")}
    >
      <div className={cn("flex-shrink-0 w-7 h-7 sm:w-8 sm:h-8 rounded-full flex items-center justify-center shadow-glass backdrop-blur-xl border border-black/5 dark:border-white/10", isUser ? "bg-cyan-100 dark:bg-cyan-900/50 text-cyan-600 dark:text-cyan-300" : "bg-indigo-100 dark:bg-indigo-900/50 text-indigo-600 dark:text-indigo-300")}>
        {isUser ? <User size={16} /> : <Cpu size={16} />}
      </div>

      <div
        className={cn(
          "rounded-2xl border px-4 sm:px-5 py-3 sm:py-4 text-[14px] sm:text-[14.5px] shadow-glass transition-all duration-300 relative overflow-hidden",
          isUser
            ? "max-w-[85%] w-fit border-cyan-500/20 dark:border-cyan-400/30 bg-cyan-50/70 dark:bg-black/60 backdrop-blur-3xl text-slate-800 dark:text-cyan-50 rounded-br-none shadow-[0_0_15px_rgba(94,234,212,0.05)] hover:shadow-[0_0_25px_rgba(94,234,212,0.15)]"
            : "w-full border-black/5 dark:border-white/5 bg-white/60 dark:bg-black/40 text-slate-800 dark:text-slate-100 backdrop-blur-3xl rounded-bl-none hover:bg-white/80 dark:hover:bg-black/50"
        )}
      >
        {isUser && <div className="absolute top-0 right-0 w-full h-full bg-gradient-to-br from-cyan-500/10 to-transparent pointer-events-none" />}
        {!isUser && <div className="absolute top-0 left-0 w-full h-full bg-gradient-to-br from-indigo-500/5 to-transparent pointer-events-none" />}

        {/* Error state */}
        {message.error && (
          <div className="flex items-center gap-2 text-rose-400 font-mono text-sm mb-3 p-2 rounded-lg bg-rose-500/10 border border-rose-400/20">
            <AlertTriangle size={14} />
            <span>{message.error}</span>
          </div>
        )}

        {/* Image previews */}
        {imageAttachments.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-3">
            {imageAttachments.map((att, i) => (
              <div key={i} className="relative group/img">
                <img
                  src={att.preview}
                  alt={att.name}
                  className="max-h-48 max-w-xs rounded-xl border border-black/10 dark:border-white/10 object-cover shadow-lg"
                />
                <div className="absolute bottom-1 left-1 right-1 rounded-md bg-white/80 dark:bg-black/60 px-2 py-0.5 text-[10px] text-slate-700 dark:text-white/60 truncate opacity-0 group-hover/img:opacity-100 transition backdrop-blur-md border border-black/5 dark:border-transparent">
                  {att.name}
                </div>
              </div>
            ))}
          </div>
        )}

        {/* File chips */}
        {fileAttachments.length > 0 && (
          <div className="flex flex-wrap gap-2 mb-3">
            {fileAttachments.map((att, i) => (
              <div key={i} className="flex items-center gap-2 rounded-lg border border-indigo-500/20 dark:border-indigo-400/20 bg-indigo-50/50 dark:bg-indigo-900/20 px-3 py-1.5 text-xs text-indigo-700 dark:text-indigo-200">
                <FileText size={13} className="text-indigo-600 dark:text-indigo-400 flex-shrink-0" />
                <span className="max-w-[150px] truncate" style={{ fontFamily: "var(--font-mono)" }}>{att.name}</span>
              </div>
            ))}
          </div>
        )}

        {/* Message content — code blocks use CodeBlock, text uses ReactMarkdown */}
        <div className="relative z-10 space-y-2">
          {message.content && parts.map((part, i) =>
            part.type === "code" ? (
              <CodeBlock
                key={i}
                code={part.value}
                language={part.lang}
                onExecute={onExecute}
              />
            ) : (
              <div key={i} className="prose-sm max-w-none">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={markdownComponents}
                >
                  {part.value}
                </ReactMarkdown>
              </div>
            )
          )}
        </div>

        <time className={cn("mt-2 block text-[10px] tracking-widest text-slate-500/0 dark:text-white/0 transition-all group-hover:text-slate-500/60 dark:group-hover:text-white/40", isUser ? "text-right" : "text-left")} style={{ fontFamily: "var(--font-mono)" }}>
          {new Date(message.timestamp).toLocaleTimeString([], { hour: "2-digit", minute: "2-digit" })}
        </time>
      </div>
    </motion.article>
  );
}
