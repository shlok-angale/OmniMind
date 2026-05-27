import { AnimatePresence, motion } from "framer-motion";
import { MessageSquarePlus, PanelLeftClose, PanelLeftOpen, Search, Trash2 } from "lucide-react";
import { useState } from "react";
import { ChatThread } from "../types/chat";
import { formatDateGroup, cn } from "../lib/utils";

type Props = {
  threads: ChatThread[];
  activeThreadId: string | null;
  collapsed: boolean;
  query: string;
  onQueryChange: (q: string) => void;
  onThreadSelect: (id: string) => void;
  onNewChat: () => void;
  onToggle: () => void;
  onDeleteThread: (id: string) => void;
};

export function Sidebar(props: Props) {
  const [confirmDeleteId, setConfirmDeleteId] = useState<string | null>(null);

  const filtered = props.threads.filter((t) =>
    t.title.toLowerCase().includes(props.query.toLowerCase())
  );
  const grouped = filtered.reduce<Record<string, ChatThread[]>>((acc, thread) => {
    const k = formatDateGroup(thread.updatedAt);
    acc[k] = acc[k] ?? [];
    acc[k].push(thread);
    return acc;
  }, {});

  const handleDelete = (e: React.MouseEvent, threadId: string) => {
    e.stopPropagation();
    if (confirmDeleteId === threadId) {
      props.onDeleteThread(threadId);
      setConfirmDeleteId(null);
    } else {
      setConfirmDeleteId(threadId);
      // Auto-cancel confirm after 3 seconds
      setTimeout(() => setConfirmDeleteId(null), 3000);
    }
  };

  return (
    <motion.aside
      animate={{ width: props.collapsed ? 56 : "clamp(200px, 22vw, 280px)" }}
      transition={{ duration: 0.3, ease: "easeInOut" }}
      className="h-full rounded-2xl border border-white/10 bg-black/40 p-3 backdrop-blur-2xl shadow-glass flex flex-col z-10 overflow-hidden"
    >
      <div className="flex items-center justify-between mb-2">
        <motion.button
          whileHover={{ scale: 1.05 }}
          whileTap={{ scale: 0.95 }}
          aria-label="Create new chat"
          onClick={props.onNewChat}
          className={cn(
            "inline-flex items-center gap-2 rounded-lg border border-cyan-400/30 bg-cyan-900/20 px-3 py-2 text-sm text-cyan-50 transition shadow-[0_0_10px_rgba(94,234,212,0.15)] hover:shadow-[0_0_15px_rgba(94,234,212,0.3)] hover:border-cyan-400/50",
            props.collapsed ? "justify-center px-2" : ""
          )}
        >
          <MessageSquarePlus size={16} className="text-cyan-400" />
          {!props.collapsed && <span className="font-medium tracking-wide">New sequence</span>}
        </motion.button>
        <motion.button
          whileHover={{ scale: 1.1 }}
          whileTap={{ scale: 0.9 }}
          aria-label="Toggle sidebar"
          onClick={props.onToggle}
          className="rounded-md p-2 text-white/60 hover:bg-white/10 hover:text-white transition"
        >
          {props.collapsed ? <PanelLeftOpen size={16} /> : <PanelLeftClose size={16} />}
        </motion.button>
      </div>

      <AnimatePresence>
        {!props.collapsed && (
          <motion.div
            initial={{ opacity: 0, x: -20 }}
            animate={{ opacity: 1, x: 0 }}
            exit={{ opacity: 0, x: -20 }}
            transition={{ duration: 0.2 }}
            className="flex-1 flex flex-col mt-2 overflow-hidden"
          >
            <div className="relative mb-4">
              <Search size={14} className="pointer-events-none absolute left-3 top-2.5 text-white/40" />
              <input
                aria-label="Search chats"
                value={props.query}
                onChange={(e) => props.onQueryChange(e.target.value)}
                className="w-full rounded-lg border border-white/10 bg-black/50 py-2 pl-9 pr-3 text-sm text-white placeholder:text-white/30 focus:border-cyan-400/50 focus:outline-none focus:ring-1 focus:ring-cyan-400/50 transition shadow-inner"
                placeholder="Search sequences..."
              />
            </div>

            <div className="flex-1 space-y-5 overflow-y-auto pr-1">
              {Object.entries(grouped).map(([group, items], groupIndex) => (
                <motion.section
                  key={group}
                  initial={{ opacity: 0, y: 10 }}
                  animate={{ opacity: 1, y: 0 }}
                  transition={{ delay: groupIndex * 0.1 }}
                >
                  <h3 className="mb-2 px-2 text-[10px] font-bold uppercase tracking-widest text-cyan-400/50">{group}</h3>
                  <div className="space-y-1.5">
                    {items.map((t) => {
                      const isActive = props.activeThreadId === t.id;
                      const isConfirming = confirmDeleteId === t.id;
                      return (
                        <motion.div
                          key={t.id}
                          className="group relative"
                          layout
                        >
                          <motion.button
                            whileHover={{ x: 4 }}
                            onClick={() => {
                              setConfirmDeleteId(null);
                              props.onThreadSelect(t.id);
                            }}
                            className={cn(
                              "relative w-full rounded-lg px-3 py-2.5 text-left text-sm transition-all duration-200 overflow-hidden pr-9",
                              isActive
                                ? "bg-gradient-to-r from-cyan-900/40 to-indigo-900/40 text-white border border-cyan-500/30 shadow-[0_0_10px_rgba(94,234,212,0.1)]"
                                : "text-white/70 border border-transparent hover:bg-white/5"
                            )}
                          >
                            {isActive && (
                              <div className="absolute left-0 top-0 bottom-0 w-1 bg-gradient-to-b from-cyan-400 to-indigo-500 shadow-[0_0_8px_#5eead4]" />
                            )}
                            <span className="truncate block pr-2 text-[13px] tracking-wide">{t.title}</span>
                          </motion.button>

                          {/* Delete button — reveals on hover */}
                          <AnimatePresence>
                            <motion.button
                              initial={{ opacity: 0 }}
                              animate={{ opacity: isConfirming ? 1 : undefined }}
                              whileHover={{ opacity: 1 }}
                              onClick={(e) => handleDelete(e, t.id)}
                              aria-label={isConfirming ? "Confirm delete" : "Delete chat"}
                              title={isConfirming ? "Click again to confirm delete" : "Delete chat"}
                              className={cn(
                                "absolute right-2 top-1/2 -translate-y-1/2 rounded-md p-1.5 opacity-0 group-hover:opacity-100 transition-all duration-200",
                                isConfirming
                                  ? "bg-red-500/20 border border-red-400/50 text-red-400"
                                  : "text-white/30 hover:text-red-400 hover:bg-red-500/10"
                              )}
                            >
                              <Trash2 size={13} />
                            </motion.button>
                          </AnimatePresence>
                        </motion.div>
                      );
                    })}
                  </div>
                </motion.section>
              ))}

              {filtered.length === 0 && (
                <p className="px-3 text-xs text-white/25 text-center mt-8">No sequences found.</p>
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>
    </motion.aside>
  );
}
