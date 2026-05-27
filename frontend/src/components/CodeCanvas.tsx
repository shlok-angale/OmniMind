import { X, Terminal, Play, Layout } from "lucide-react";
import { motion, AnimatePresence } from "framer-motion";

type Props = {
  isOpen: boolean;
  onClose: () => void;
  output: string;
  isHtml: boolean;
  language: string;
};

export function CodeCanvas({ isOpen, onClose, output, isHtml, language }: Props) {
  return (
    <AnimatePresence>
      {isOpen && (
        <motion.div
          initial={{ x: "100%" }}
          animate={{ x: 0 }}
          exit={{ x: "100%" }}
          transition={{ type: "spring", damping: 25, stiffness: 200 }}
          className="fixed right-0 top-0 z-50 h-screen w-[45vw] border-l border-black/10 dark:border-white/10 bg-white/90 dark:bg-[#0a0a0a]/90 backdrop-blur-3xl shadow-2xl flex flex-col"
        >
          {/* Header */}
          <div className="flex items-center justify-between p-4 border-b border-black/10 dark:border-white/10 bg-black/5 dark:bg-white/5">
            <div className="flex items-center gap-3">
              <div className="p-2 rounded-lg bg-indigo-500/10 dark:bg-indigo-500/20 text-indigo-600 dark:text-indigo-400">
                {isHtml ? <Layout size={18} /> : <Terminal size={18} />}
              </div>
              <div>
                <h3 className="text-sm font-semibold text-slate-800 dark:text-white">
                  {isHtml ? "Live Preview" : "Virtual Terminal"}
                </h3>
                <p className="text-[10px] text-slate-500 dark:text-white/40 font-mono uppercase tracking-widest">
                  {language}
                </p>
              </div>
            </div>
            <button
              onClick={onClose}
              className="p-2 rounded-full hover:bg-black/5 dark:hover:bg-white/10 text-slate-500 dark:text-white/60 transition-colors"
            >
              <X size={20} />
            </button>
          </div>

          {/* Content */}
          <div className="flex-1 overflow-auto p-6">
            {isHtml ? (
              <iframe
                title="Preview"
                srcDoc={output}
                className="w-full h-full bg-white rounded-xl shadow-inner border border-black/5 dark:border-transparent"
                sandbox="allow-scripts"
              />
            ) : (
              <div className="font-mono text-sm text-emerald-600 dark:text-emerald-400 bg-slate-100 dark:bg-black/40 p-4 rounded-xl border border-black/5 dark:border-white/5 h-full overflow-auto whitespace-pre-wrap selection:bg-emerald-500/30">
                <div className="flex items-center gap-2 text-slate-400 dark:text-white/30 mb-4 pb-2 border-b border-black/5 dark:border-white/5">
                  <Play size={12} />
                  <span>Execution Output</span>
                </div>
                {output || "No output returned."}
              </div>
            )}
          </div>

          {/* Footer */}
          <div className="p-4 border-t border-black/10 dark:border-white/10 bg-black/5 dark:bg-black/20 text-center">
            <p className="text-[10px] text-slate-400 dark:text-white/20 uppercase tracking-tighter font-mono">
              OmniMind Virtual Environment v1.0 • Isolated Sandbox
            </p>
          </div>
        </motion.div>
      )}
    </AnimatePresence>
  );
}
