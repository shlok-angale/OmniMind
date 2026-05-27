import { motion } from "framer-motion";
import { MoonStar, SunMedium, Settings2 } from "lucide-react";
import { ChatSettingsState, ModelOption } from "../types/chat";

type Props = {
  collapsed: boolean;
  settings: ChatSettingsState;
  options: ModelOption[];
  isDark: boolean;
  onToggle: () => void;
  onThemeToggle: () => void;
  onSettingsChange: (patch: Partial<ChatSettingsState>) => void;
};

const describeTemp = (t: number) => (t < 0.3 ? "Precise" : t < 0.7 ? "Balanced" : "Creative");

export function SettingsPanel({ collapsed, settings, options, isDark, onSettingsChange, onThemeToggle }: Props) {
  return (
    <motion.aside
      animate={{ width: collapsed ? 0 : 320 }}
      transition={{ duration: 0.3, ease: "easeInOut" }}
      className="hidden h-full overflow-hidden rounded-2xl border border-black/5 dark:border-white/10 bg-white/40 dark:bg-black/40 p-0 backdrop-blur-2xl shadow-glass xl:block z-10"
    >
      <div className="h-full space-y-6 p-5 text-sm text-slate-800 dark:text-white/90 overflow-y-auto">
        <div className="flex items-center justify-between pb-4 border-b border-black/5 dark:border-white/10">
          <h2 className="text-sm font-bold tracking-widest uppercase text-cyan-600 dark:text-cyan-400 flex items-center gap-2">
            <Settings2 size={16} /> Parameters
          </h2>
          <motion.button 
            whileHover={{ scale: 1.1, rotate: 15 }}
            whileTap={{ scale: 0.9 }}
            onClick={onThemeToggle} 
            className="rounded-lg border border-black/5 dark:border-white/10 p-2 hover:bg-black/5 dark:hover:bg-white/10 text-cyan-600 dark:text-cyan-300 transition shadow-inner bg-black/5 dark:bg-black/30" 
            aria-label="Toggle theme"
          >
            {isDark ? <SunMedium size={16} /> : <MoonStar size={16} />}
          </motion.button>
        </div>

        <div className="space-y-5">
          <label className="block space-y-2">
            <span className="text-xs font-semibold tracking-wide text-slate-500 dark:text-white/50 uppercase">Neural Engine</span>
            <div className="relative">
              <select
                value={settings.model}
                onChange={(e) => onSettingsChange({ model: e.target.value })}
                className="w-full appearance-none rounded-lg border border-black/5 dark:border-white/10 bg-black/5 dark:bg-black/50 px-3 py-2.5 text-slate-800 dark:text-white/90 focus:outline-none focus:border-cyan-400/50 focus:ring-1 focus:ring-cyan-400/50 transition shadow-inner cursor-pointer"
              >
                {options.map((m) => (
                  <option key={m.id} value={m.id} className="bg-white dark:bg-slate-900 text-slate-800 dark:text-white">
                    {m.label}
                  </option>
                ))}
              </select>
              <div className="pointer-events-none absolute inset-y-0 right-0 flex items-center px-3 text-cyan-600 dark:text-cyan-400">
                <svg className="h-4 w-4 fill-current" xmlns="http://www.w3.org/2000/svg" viewBox="0 0 20 20">
                  <path d="M9.293 12.95l.707.707L15.657 8l-1.414-1.414L10 10.828 5.757 6.586 4.343 8z" />
                </svg>
              </div>
            </div>
          </label>

          <label className="block space-y-2 group">
            <div className="flex justify-between text-xs font-semibold tracking-wide text-slate-500 dark:text-white/50 uppercase">
              <span>Creativity</span>
              <span className="text-cyan-600/80 dark:text-cyan-400/80">{settings.temperature.toFixed(1)} ({describeTemp(settings.temperature)})</span>
            </div>
            <input
              type="range"
              min={0}
              max={1}
              step={0.1}
              value={settings.temperature}
              onChange={(e) => onSettingsChange({ temperature: Number(e.target.value) })}
              className="w-full h-1.5 bg-black/10 dark:bg-white/10 rounded-lg appearance-none cursor-pointer accent-cyan-500 dark:accent-cyan-400 hover:accent-cyan-600 dark:hover:accent-cyan-300 transition"
            />
          </label>

          <label className="block space-y-2">
            <span className="text-xs font-semibold tracking-wide text-slate-500 dark:text-white/50 uppercase">Max Output Tokens</span>
            <input
              type="number"
              min={128}
              max={32000}
              value={settings.maxTokens}
              onChange={(e) => onSettingsChange({ maxTokens: Number(e.target.value) })}
              className="w-full rounded-lg border border-black/5 dark:border-white/10 bg-black/5 dark:bg-black/50 px-3 py-2 text-slate-800 dark:text-white/90 focus:outline-none focus:border-cyan-400/50 focus:ring-1 focus:ring-cyan-400/50 transition shadow-inner font-mono text-sm"
            />
          </label>

          <label className="block space-y-2">
            <span className="text-xs font-semibold tracking-wide text-slate-500 dark:text-white/50 uppercase">System Directives</span>
            <textarea
              rows={4}
              value={settings.systemPrompt}
              onChange={(e) => onSettingsChange({ systemPrompt: e.target.value })}
              className="w-full resize-none rounded-lg border border-black/5 dark:border-white/10 bg-black/5 dark:bg-black/50 px-3 py-2 text-slate-700 dark:text-white/80 focus:outline-none focus:border-cyan-400/50 focus:ring-1 focus:ring-cyan-400/50 transition shadow-inner text-[13px] leading-relaxed font-mono"
            />
          </label>

          <div className="pt-2 space-y-2">
            {[
              ["streaming", "Real-time Streaming"],
              ["markdown", "Markdown Parsing"],
              ["syntaxHighlight", "Syntax Highlighting"],
            ].map(([key, label]) => (
              <label key={key} className="flex items-center justify-between rounded-lg border border-black/5 dark:border-white/5 bg-black/5 dark:bg-white/5 px-3 py-2.5 cursor-pointer hover:bg-black/10 dark:hover:bg-white/10 transition group">
                <span className="text-[13px] text-slate-600 dark:text-white/70 group-hover:text-slate-800 dark:group-hover:text-white transition">{label}</span>
                <div className="relative inline-block w-8 align-middle select-none transition duration-200 ease-in">
                  <input
                    type="checkbox"
                    checked={Boolean(settings[key as keyof ChatSettingsState])}
                    onChange={(e) => onSettingsChange({ [key]: e.target.checked } as Partial<ChatSettingsState>)}
                    className="toggle-checkbox absolute block w-4 h-4 rounded-full bg-white border-4 border-transparent appearance-none cursor-pointer transition-transform duration-200 ease-in-out"
                    style={{ transform: Boolean(settings[key as keyof ChatSettingsState]) ? 'translateX(100%)' : 'translateX(0)', backgroundColor: Boolean(settings[key as keyof ChatSettingsState]) ? '#5eead4' : '#9ca3af' }}
                  />
                  <label className="toggle-label block overflow-hidden h-4 rounded-full bg-black/10 dark:bg-black/50 border border-black/10 dark:border-white/10 cursor-pointer"></label>
                </div>
              </label>
            ))}
          </div>
        </div>
      </div>
    </motion.aside>
  );
}
