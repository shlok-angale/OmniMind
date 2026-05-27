import { FormEvent, useEffect, useMemo, useRef, useState } from "react";
import { AnimatePresence, motion } from "framer-motion";
import { ArrowDown, SendHorizontal, TerminalSquare, Paperclip, X, FileText, Image as ImageIcon } from "lucide-react";
import { ChatMessage } from "../types/chat";
import { estimateTokens, cn } from "../lib/utils";
import { MessageBubble } from "./MessageBubble";
import { DecryptedText } from "./DecryptedText";
import { AnimatedList } from "./AnimatedList";

type AttachedFile = {
  file: File;
  preview?: string; // data URL for images
  extractedText?: string;
  fileId?: string;
  uploading: boolean;
  error?: string;
};

type Props = {
  messages: ChatMessage[];
  input: string;
  loading: boolean;
  maxContextTokens: number;
  contextUsedTokens: number;
  threadId: string | null;
  onInputChange: (v: string) => void;
  onSubmit: (attachments: AttachedFile[]) => void;
  onExecute?: (code: string, language: string) => void;
};

export function ChatWindow(props: Props) {
  const listRef = useRef<HTMLDivElement>(null);
  const textRef = useRef<HTMLTextAreaElement>(null);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const [isFocused, setIsFocused] = useState(false);
  const [attachments, setAttachments] = useState<AttachedFile[]>([]);
  const [isDragging, setIsDragging] = useState(false);

  const nearLimit = estimateTokens(props.input) > Math.floor(props.maxContextTokens * 0.7);
  const contextPercent = Math.min(100, Math.round((props.contextUsedTokens / props.maxContextTokens) * 100));

  useEffect(() => {
    const el = textRef.current;
    if (!el) return;
    el.style.height = "auto";
    el.style.height = `${Math.min(el.scrollHeight, 220)}px`;
  }, [props.input]);

  useEffect(() => {
    listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" });
  }, [props.messages, props.loading]);

  const onKeyDown = (e: React.KeyboardEvent<HTMLTextAreaElement>) => {
    if ((e.ctrlKey || e.metaKey) && e.key === "Enter") {
      e.preventDefault();
      handleSubmit(e as unknown as FormEvent);
    }
  };

  const uploadFile = async (attached: AttachedFile, index: number) => {
    if (!props.threadId) return;
    const formData = new FormData();
    formData.append("file", attached.file);
    try {
      const res = await fetch(`/api/upload?thread_id=${props.threadId}`, {
        method: "POST",
        body: formData,
      });
      const data = await res.json();
      setAttachments(prev => prev.map((a, i) =>
        i === index
          ? { ...a, uploading: false, fileId: data.file_id, extractedText: data.extracted_text }
          : a
      ));
    } catch (err) {
      setAttachments(prev => prev.map((a, i) =>
        i === index ? { ...a, uploading: false, error: "Upload failed" } : a
      ));
    }
  };

  const addFiles = (files: FileList | File[]) => {
    const fileArr = Array.from(files);
    const newAttachments: AttachedFile[] = fileArr.map(file => {
      const isImage = file.type.startsWith("image/");
      const attached: AttachedFile = { file, uploading: true };
      if (isImage) {
        const reader = new FileReader();
        reader.onload = (e) => {
          setAttachments(prev => prev.map(a => a.file === file ? { ...a, preview: e.target?.result as string } : a));
        };
        reader.readAsDataURL(file);
      }
      return attached;
    });

    setAttachments(prev => {
      const updated = [...prev, ...newAttachments];
      // Start uploading new ones
      newAttachments.forEach((_, relIdx) => {
        const idx = prev.length + relIdx;
        setTimeout(() => uploadFile(updated[idx], idx), 0);
      });
      return updated;
    });
  };

  const removeAttachment = (index: number) => {
    setAttachments(prev => prev.filter((_, i) => i !== index));
  };

  const handleDragOver = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(true);
  };

  const handleDragLeave = () => setIsDragging(false);

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault();
    setIsDragging(false);
    if (e.dataTransfer.files.length) {
      addFiles(e.dataTransfer.files);
    }
  };

  const handleSubmit = (e: FormEvent) => {
    e.preventDefault();
    if (attachments.some(a => a.uploading)) return; // wait for uploads
    props.onSubmit(attachments);
    setAttachments([]);
  };

  const inputTokens = useMemo(() => estimateTokens(props.input), [props.input]);

  return (
    <section
      className="relative flex h-full flex-1 flex-col bg-transparent z-0"
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleDrop}
    >
      {/* Drag overlay */}
      <AnimatePresence>
        {isDragging && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="absolute inset-0 z-50 flex items-center justify-center rounded-2xl border-2 border-dashed border-cyan-400/60 bg-white/60 dark:bg-black/60 backdrop-blur-2xl"
          >
            <div className="text-center">
              <Paperclip size={40} className="mx-auto mb-3 text-cyan-600 dark:text-cyan-400" />
              <p className="font-mono text-sm text-cyan-700 dark:text-cyan-300 tracking-widest uppercase">Drop files to attach</p>
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Floating header */}
      <div className="absolute top-3 left-1/2 -translate-x-1/2 z-20 w-full max-w-5xl px-3 sm:px-4">
        <header className="rounded-2xl border border-black/5 dark:border-white/10 bg-white/50 dark:bg-black/50 backdrop-blur-2xl px-6 py-3 flex items-center justify-between shadow-glass">
          <div className="flex items-center gap-3">
            <TerminalSquare size={18} className="text-cyan-600 dark:text-cyan-400" />
            <h1 className="text-xs font-bold tracking-widest text-slate-800 dark:text-white/90 uppercase" style={{ fontFamily: "var(--font-mono)" }}>OmniMind</h1>
          </div>
          <div className="w-48">
            <div className="mb-1.5 flex justify-between text-[9px] tracking-widest text-slate-500 dark:text-white/50 uppercase" style={{ fontFamily: "var(--font-mono)" }}>
              <span>Context</span>
              <span className="text-cyan-600/80 dark:text-cyan-400/80">{props.contextUsedTokens} / {props.maxContextTokens}</span>
            </div>
            <div className="h-1 rounded-full bg-black/10 dark:bg-black/60 shadow-inner overflow-hidden border border-black/5 dark:border-white/5">
              <motion.div
                className="h-full bg-gradient-to-r from-cyan-400 via-indigo-500 to-purple-500"
                animate={{ width: `${contextPercent}%` }}
                transition={{ type: "spring", stiffness: 100 }}
              />
            </div>
          </div>
        </header>
      </div>

      {/* Messages */}
      <div ref={listRef} className="flex-1 space-y-4 overflow-y-auto px-3 sm:px-6 md:px-10 lg:px-16 xl:px-24 pt-24 pb-6 scroll-smooth z-0 relative">
        {props.messages.length === 0 ? (
          <motion.div
            initial={{ opacity: 0, scale: 0.9 }}
            animate={{ opacity: 1, scale: 1 }}
            className="flex h-full flex-col items-center justify-center text-center opacity-60"
          >
            <div className="w-24 h-24 mb-6 rounded-full bg-gradient-to-br from-cyan-400/20 to-indigo-500/20 flex items-center justify-center shadow-[0_0_30px_rgba(94,234,212,0.1)] border border-cyan-400/20">
              <TerminalSquare size={40} className="text-cyan-300 opacity-80" />
            </div>
            <h2 className="text-xl font-bold tracking-widest text-transparent bg-clip-text bg-gradient-to-r from-slate-600 to-slate-400 dark:from-white dark:to-white/50 mb-2" style={{ fontFamily: "var(--font-mono)" }}>
              <DecryptedText text="OMNIMIND INITIALIZED" speed={60} delay={300} />
            </h2>
            <p className="text-sm text-cyan-700/60 dark:text-cyan-200/50 max-w-md" style={{ fontFamily: "var(--font-mono)" }}>
              Awaiting commands. Enter natural language queries or paste source code to begin.
            </p>
          </motion.div>
        ) : (
          <AnimatedList>
            {props.messages.map((message, i) => (
              <MessageBubble
                key={message.id}
                message={message}
                index={i}
                onExecute={props.onExecute}
              />
            ))}
          </AnimatedList>
        )}
        <AnimatePresence>
          {props.loading && (
            <motion.div initial={{ opacity: 0, y: 10 }} animate={{ opacity: 1, y: 0 }} exit={{ opacity: 0, scale: 0.95 }} className="flex items-center gap-3 text-cyan-300/70 text-xs tracking-widest uppercase" style={{ fontFamily: "var(--font-mono)" }}>
              <span className="flex gap-1.5">
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-cyan-400 [animation-delay:-0.3s] shadow-[0_0_5px_#5eead4]" />
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-indigo-400 [animation-delay:-0.15s] shadow-[0_0_5px_#818cf8]" />
                <span className="h-1.5 w-1.5 animate-pulse rounded-full bg-fuchsia-400 shadow-[0_0_5px_#e879f9]" />
              </span>
              Processing Node...
            </motion.div>
          )}
        </AnimatePresence>
      </div>

      {/* Input area */}
      <div className="px-3 sm:px-6 md:px-10 lg:px-16 xl:px-24 pb-4 pt-2 z-10 relative">
        <div className={cn("relative rounded-2xl transition-all duration-300 p-[1px]", isFocused ? "rainbow-border shadow-[0_0_20px_rgba(94,234,212,0.15)]" : "bg-black/10 dark:bg-white/10")}>
          <form onSubmit={handleSubmit} className="rounded-2xl bg-white/80 dark:bg-[#030303] backdrop-blur-2xl p-3 shadow-glass relative z-10 flex flex-col gap-2">

            {/* Attachment previews */}
            <AnimatePresence>
              {attachments.length > 0 && (
                <motion.div
                  initial={{ opacity: 0, height: 0 }}
                  animate={{ opacity: 1, height: "auto" }}
                  exit={{ opacity: 0, height: 0 }}
                  className="flex flex-wrap gap-2 pb-2 border-b border-white/5"
                >
                  {attachments.map((att, i) => (
                    <motion.div
                      key={i}
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      exit={{ opacity: 0, scale: 0.8 }}
                      className="relative flex items-center gap-2 rounded-lg border border-black/10 dark:border-white/10 bg-black/5 dark:bg-white/5 px-3 py-1.5 text-xs text-slate-700 dark:text-white/70"
                    >
                      {att.preview ? (
                        <img src={att.preview} alt="preview" className="h-6 w-6 rounded object-cover" />
                      ) : att.file.type.startsWith("image/") ? (
                        <ImageIcon size={14} className="text-cyan-600 dark:text-cyan-400" />
                      ) : (
                        <FileText size={14} className="text-indigo-600 dark:text-indigo-400" />
                      )}
                      <span className="max-w-[120px] truncate" style={{ fontFamily: "var(--font-mono)" }}>{att.file.name}</span>
                      {att.uploading && (
                        <span className="ml-1 h-1.5 w-1.5 rounded-full bg-cyan-400 animate-pulse" />
                      )}
                      {att.error && <span className="text-red-400 text-[10px]">!</span>}
                      <button
                        type="button"
                        onClick={() => removeAttachment(i)}
                        className="ml-1 text-white/30 hover:text-red-400 transition"
                      >
                        <X size={12} />
                      </button>
                    </motion.div>
                  ))}
                </motion.div>
              )}
            </AnimatePresence>

            <textarea
              ref={textRef}
              aria-label="Message input"
              placeholder="Inject command stream... (Ctrl+Enter to execute)"
              value={props.input}
              onKeyDown={onKeyDown}
              onChange={(e) => props.onInputChange(e.target.value)}
              onFocus={() => setIsFocused(true)}
              onBlur={() => setIsFocused(false)}
              className="max-h-64 w-full resize-none bg-transparent text-[14.5px] text-slate-800 dark:text-white placeholder:text-slate-400 dark:placeholder:text-white/25 focus:outline-none leading-relaxed tracking-wide"
              style={{ fontFamily: "var(--font-ui)" }}
              rows={1}
            />

            <div className="flex items-center justify-between border-t border-white/5 pt-2">
              <div className="flex items-center gap-2">
                {/* Attach button */}
                <motion.button
                  type="button"
                  whileHover={{ scale: 1.08 }}
                  whileTap={{ scale: 0.93 }}
                  onClick={() => fileInputRef.current?.click()}
                  aria-label="Attach file"
                  className="rounded-lg border border-black/10 dark:border-white/10 bg-black/5 dark:bg-white/5 p-1.5 text-slate-500 dark:text-white/40 hover:text-cyan-600 dark:hover:text-cyan-300 hover:border-cyan-500/30 dark:hover:border-cyan-400/30 transition"
                >
                  <Paperclip size={15} />
                </motion.button>
                <input
                  ref={fileInputRef}
                  type="file"
                  multiple
                  className="hidden"
                  onChange={(e) => e.target.files && addFiles(e.target.files)}
                  accept="image/*,.pdf,.txt,.md,.py,.js,.ts,.jsx,.tsx,.html,.css,.json,.csv,.yaml,.yml,.sh,.xml"
                />

                <div className={cn("text-[10px] uppercase tracking-widest transition", nearLimit ? "text-amber-500 dark:text-amber-400" : "text-slate-400 dark:text-white/25")} style={{ fontFamily: "var(--font-mono)" }}>
                  {inputTokens} tokens
                </div>
              </div>

              <motion.button
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
                type="submit"
                aria-label="Send message"
                disabled={props.loading || (!props.input.trim() && attachments.length === 0) || attachments.some(a => a.uploading)}
                className="inline-flex items-center gap-2 rounded-xl border border-cyan-500/40 dark:border-cyan-400/40 bg-gradient-to-r from-cyan-100 to-indigo-100 dark:from-cyan-900/40 dark:to-indigo-900/40 px-4 py-2 text-[13px] font-semibold tracking-widest text-cyan-900 dark:text-white transition disabled:cursor-not-allowed disabled:opacity-50 disabled:border-black/10 dark:disabled:border-white/10 hover:shadow-[0_0_15px_rgba(94,234,212,0.2)] hover:border-cyan-400 dark:hover:border-cyan-300"
                style={{ fontFamily: "var(--font-mono)" }}
              >
                EXEC <SendHorizontal size={14} className="text-cyan-600 dark:text-cyan-300" />
              </motion.button>
            </div>
          </form>
        </div>
      </div>

      <motion.button
        whileHover={{ scale: 1.1, y: 2 }}
        whileTap={{ scale: 0.9 }}
        aria-label="Scroll to bottom"
        onClick={() => listRef.current?.scrollTo({ top: listRef.current.scrollHeight, behavior: "smooth" })}
        className="absolute bottom-28 right-4 sm:right-8 rounded-full border border-black/10 dark:border-white/10 bg-white/40 dark:bg-black/40 p-2.5 text-cyan-600/70 dark:text-cyan-400/70 shadow-glass backdrop-blur-xl hover:bg-white/60 dark:hover:bg-black/60 hover:text-cyan-700 dark:hover:text-cyan-300 transition-colors z-20"
      >
        <ArrowDown size={18} />
      </motion.button>
    </section>
  );
}
