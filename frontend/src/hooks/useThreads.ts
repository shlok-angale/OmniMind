import { useState, useEffect, useCallback } from "react";
import { ChatThread, ChatMessage } from "../types/chat";

export function useThreads() {
  const [threads, setThreads] = useState<ChatThread[]>([]);
  const [loading, setLoading] = useState(true);

  const fetchThreads = useCallback(async () => {
    try {
      const res = await fetch("/api/threads");
      if (res.ok) {
        const data = await res.json();
        const mappedThreads: ChatThread[] = data.map((t: any) => ({
          id: t.id,
          title: t.title,
          updatedAt: t.updated_at,
        }));
        setThreads(mappedThreads);
      }
    } catch (err) {
      console.error("Failed to fetch threads", err);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    fetchThreads();
  }, [fetchThreads]);

  const createThread = useCallback(async (title: string = "New conversation"): Promise<ChatThread> => {
    const newThread: ChatThread = {
      id: crypto.randomUUID(),
      title,
      updatedAt: new Date().toISOString(),
    };
    
    // Optimistic update
    setThreads(prev => [newThread, ...prev]);
    
    try {
      await fetch("/api/threads", {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({ id: newThread.id, title: newThread.title }),
      });
    } catch (err) {
      console.error("Failed to save new thread", err);
    }
    
    return newThread;
  }, []);

  const deleteThread = useCallback(async (threadId: string) => {
    // Optimistic removal
    setThreads(prev => prev.filter(t => t.id !== threadId));
    try {
      await fetch(`/api/threads/${threadId}`, { method: "DELETE" });
    } catch (err) {
      console.error("Failed to delete thread", err);
      // Refetch to restore consistent state on failure
      fetchThreads();
    }
  }, [fetchThreads]);

  const fetchMessages = useCallback(async (threadId: string): Promise<ChatMessage[]> => {
    try {
      const res = await fetch(`/api/threads/${threadId}/messages`);
      if (res.ok) {
        const data = await res.json();
        return data.map((m: any) => ({
          id: m.id,
          role: m.role,
          content: m.content,
          timestamp: m.timestamp,
        }));
      }
    } catch (err) {
      console.error("Failed to fetch messages for thread", err);
    }
    return [];
  }, []);

  return {
    threads,
    loading,
    createThread,
    deleteThread,
    fetchMessages,
    refreshThreads: fetchThreads,
  };
}
