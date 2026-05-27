import { useEffect, useState, useCallback } from "react";
import { AuroraBackground } from "./components/AuroraBackground";
import { ChatWindow } from "./components/ChatWindow";
import { SettingsPanel } from "./components/SettingsPanel";
import { Sidebar } from "./components/Sidebar";
import { CodeCanvas } from "./components/CodeCanvas";
import { useTheme } from "./hooks/useTheme";
import { useThreads } from "./hooks/useThreads";
import { ChatMessage, ChatSettingsState, ModelOption } from "./types/chat";

const models: ModelOption[] = [
  { id: "auto", label: "Auto (Routed)", badge: "OmniMind" },
  { id: "groq/llama-3.3-70b-versatile", label: "Llama 3.3 70B", badge: "Groq" },
  { id: "groq/llama-3.1-8b-instant", label: "Llama 3.1 8B", badge: "Groq" },
  { id: "gemini/gemini-2.0-flash", label: "Gemini 2.0 Flash", badge: "Google" },
  { id: "nvidia_nim/meta/llama-3.2-90b-vision-instruct", label: "Llama 3.2 90B Vision", badge: "NVIDIA NIM" },
  { id: "nvidia_nim/meta/llama-3.2-11b-vision-instruct", label: "Llama 3.2 11B Vision", badge: "NVIDIA NIM" },
  { id: "nvidia_nim/meta/llama-3.1-405b-instruct", label: "Llama 3.1 405B", badge: "NVIDIA NIM" },
  { id: "nvidia_nim/meta/llama-3.1-70b-instruct", label: "Llama 3.1 70B", badge: "NVIDIA NIM" },
  { id: "nvidia_nim/nvidia/llama-3.1-nemotron-70b-instruct", label: "Nemotron 70B", badge: "NVIDIA NIM" },
];

type AttachedFile = {
  file: File;
  preview?: string;
  extractedText?: string;
  fileId?: string;
  uploading: boolean;
  error?: string;
};

export default function App() {
  const { isDark, toggleTheme } = useTheme();
  const { threads, loading: threadsLoading, createThread, deleteThread, fetchMessages, refreshThreads } = useThreads();

  const [activeThreadId, setActiveThreadId] = useState<string | null>(null);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [leftCollapsed, setLeftCollapsed] = useState(false);
  const [rightCollapsed, setRightCollapsed] = useState(false);
  const [search, setSearch] = useState("");
  const [backendTokenUsage, setBackendTokenUsage] = useState<number>(0);

  // Execution states
  const [canvasOpen, setCanvasOpen] = useState(false);
  const [executionOutput, setExecutionOutput] = useState("");
  const [isHtmlOutput, setIsHtmlOutput] = useState(false);
  const [executionLang, setExecutionLang] = useState("");

  const [settings, setSettings] = useState<ChatSettingsState>({
    model: models[0].id,
    temperature: 0.3,
    maxTokens: 4096,
    systemPrompt: `You are OmniMind, a powerful personal AI assistant. Always respond using proper markdown formatting suited to the content type:
- For letters, emails, or formal documents: use the correct document structure (date, salutation, body paragraphs, closing).
- For lists or bullet points: use markdown \`-\` bullets or numbered lists. Keep each point concise.
- For technical explanations or code: use headers (\`##\`), code blocks (\`\`\`lang), and inline \`code\` where appropriate.
- For comparisons: use markdown tables.
- For conversational answers: use plain prose without unnecessary structure.
- Always use **bold** for key terms, and \`##\` / \`###\` headers to separate major sections in longer responses.
- Never output raw asterisks or markdown syntax as literal text — always render it properly.`,
    streaming: true,
    markdown: true,
    syntaxHighlight: true,
  });

  // Auto-title polling: after sending first message, poll thread list after 3s for updated title
  const pollForTitle = useCallback((threadId: string) => {
    setTimeout(() => {
      refreshThreads();
    }, 3000);
  }, [refreshThreads]);

  // Auto-collapse sidebar on small screens
  useEffect(() => {
    const handleResize = () => {
      if (window.innerWidth < 768) {
        setLeftCollapsed(true);
        setRightCollapsed(true);
      }
    };
    handleResize();
    window.addEventListener("resize", handleResize);
    return () => window.removeEventListener("resize", handleResize);
  }, []);

  // Handle initial thread load
  useEffect(() => {
    if (!activeThreadId && threads.length > 0) {
      setActiveThreadId(threads[0].id);
    } else if (!activeThreadId && !threadsLoading && threads.length === 0) {
      createThread("New conversation").then(t => setActiveThreadId(t.id));
    }
  }, [threads, activeThreadId, threadsLoading, createThread]);

  // Load messages when thread changes
  useEffect(() => {
    if (activeThreadId) {
      setLoading(true);
      fetchMessages(activeThreadId).then(msgs => {
        setMessages(msgs);
        setBackendTokenUsage(0);
        setLoading(false);
      });
    }
  }, [activeThreadId, fetchMessages]);

  const maxContextTokens = 32000;

  const onSend = async (attachments: AttachedFile[]) => {
    if ((!input.trim() && attachments.length === 0) || loading || !activeThreadId) return;

    const isFirstMessage = messages.filter(m => m.role === "user").length === 0;

    // Build plain-text user content
    let userContent = input;
    const imageAttachments = attachments.filter(a => a.file.type.startsWith("image/"));
    const docAttachments = attachments.filter(a => !a.file.type.startsWith("image/"));

    // Collect all file_ids: images go to multimodal content, docs go to RAG retrieval
    const imageFileIds = imageAttachments
      .filter(a => a.fileId)
      .map(a => a.fileId as string);
    
    const docFileIds = docAttachments
      .filter(a => a.fileId)
      .map(a => a.fileId as string);

    const allFileIds = [...imageFileIds, ...docFileIds];

    // Build attachment metadata for bubble preview
    const attachmentMeta = attachments.map(a => ({
      name: a.file.name,
      contentType: a.file.type,
      preview: a.preview,
      fileId: a.fileId,
    }));

    const userMsgId = crypto.randomUUID();
    const userMessage = {
      id: userMsgId,
      role: "user" as const,
      content: userContent,
      timestamp: new Date().toISOString(),
      attachments: attachmentMeta,
    };

    setMessages((prev) => [...prev, userMessage]);
    setInput("");
    setLoading(true);

    const assistantMsgId = crypto.randomUUID();
    setMessages((prev) => [...prev, {
      id: assistantMsgId,
      role: "assistant" as const,
      content: "",
      timestamp: new Date().toISOString(),
      isStreaming: true,
    }]);

    try {
      const response = await fetch("/api/chat", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          messages: [...messages, { role: "user", content: userContent }],
          settings: settings,
          thread_id: activeThreadId,
          file_ids: allFileIds,
        }),
      });

      if (!response.ok || !response.body) {
        const errText = await response.text().catch(() => "Unknown error");
        throw new Error(`Backend error ${response.status}: ${errText}`);
      }

      const reader = response.body.getReader();
      const decoder = new TextDecoder("utf-8");
      let done = false;
      let buffer = "";

      while (!done) {
        const { value, done: readerDone } = await reader.read();
        done = readerDone;
        if (value) {
          buffer += decoder.decode(value, { stream: true });
          const parts = buffer.split("\n\n");
          buffer = parts.pop() || "";

          for (const ev of parts) {
            if (ev.startsWith("data: ")) {
              const dataStr = ev.substring(6).trim();
              if (dataStr === "[DONE]") continue;
              try {
                const data = JSON.parse(dataStr);
                if (data.type === "token") {
                  setMessages(prev => prev.map(m =>
                    m.id === assistantMsgId ? { ...m, content: m.content + data.content } : m
                  ));
                } else if (data.type === "usage" && data.usage) {
                  setBackendTokenUsage(data.usage.total_tokens || data.usage.prompt_tokens || 0);
                }
              } catch (e) {
                console.error("Failed to parse SSE JSON:", dataStr, e);
              }
            }
          }
        }
      }

      refreshThreads();
      if (isFirstMessage) pollForTitle(activeThreadId);

    } catch (error) {
      setMessages((prev) => prev.map(m =>
        m.id === assistantMsgId ? { ...m, error: error instanceof Error ? error.message : "Unknown error", isStreaming: false } : m
      ));
    } finally {
      setMessages((prev) => prev.map(m =>
        m.id === assistantMsgId ? { ...m, isStreaming: false } : m
      ));
      setLoading(false);
    }
  };

  const handleExecute = async (code: string, language: string) => {
    setCanvasOpen(true);
    setExecutionLang(language);
    setExecutionOutput("Executing...");
    setIsHtmlOutput(language.toLowerCase() === "html");

    try {
      const res = await fetch("/api/execute", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ code, language }),
      });
      const data = await res.json();
      setExecutionOutput(data.output);
      setIsHtmlOutput(data.is_html);
    } catch (e) {
      setExecutionOutput(`Failed to execute: ${e instanceof Error ? e.message : "Unknown error"}`);
      setIsHtmlOutput(false);
    }
  };

  return (
    <main className={`h-screen w-screen overflow-hidden ${isDark ? "dark" : "light"}`}>
      <AuroraBackground>
        <div className="flex h-full w-full p-2 sm:p-3 md:p-4 gap-2 sm:gap-3 md:gap-4 text-slate-800 dark:text-white">
          <Sidebar
            threads={threads}
            activeThreadId={activeThreadId}
            collapsed={leftCollapsed}
            query={search}
            onQueryChange={setSearch}
            onThreadSelect={(id) => {
              setActiveThreadId(id);
              setMessages([]);
            }}
            onToggle={() => setLeftCollapsed((v) => !v)}
            onNewChat={async () => {
              const thread = await createThread();
              setActiveThreadId(thread.id);
              setMessages([]);
            }}
            onDeleteThread={async (id) => {
              await deleteThread(id);
              // If the deleted thread was active, switch to the next available one
              if (activeThreadId === id) {
                const remaining = threads.filter(t => t.id !== id);
                if (remaining.length > 0) {
                  setActiveThreadId(remaining[0].id);
                  setMessages([]);
                } else {
                  const newThread = await createThread();
                  setActiveThreadId(newThread.id);
                  setMessages([]);
                }
              }
            }}
          />
          <ChatWindow
            messages={messages}
            input={input}
            loading={loading}
            contextUsedTokens={backendTokenUsage}
            maxContextTokens={maxContextTokens}
            threadId={activeThreadId}
            onInputChange={setInput}
            onSubmit={onSend}
            onExecute={handleExecute}
          />
          <SettingsPanel
            collapsed={rightCollapsed}
            settings={settings}
            options={models}
            isDark={isDark}
            onToggle={() => setRightCollapsed((v) => !v)}
            onThemeToggle={toggleTheme}
            onSettingsChange={(patch) => setSettings((s) => ({ ...s, ...patch }))}
          />
        </div>
      </AuroraBackground>
      <CodeCanvas
        isOpen={canvasOpen}
        onClose={() => setCanvasOpen(false)}
        output={executionOutput}
        isHtml={isHtmlOutput}
        language={executionLang}
      />
    </main>
  );
}
