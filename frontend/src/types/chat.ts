export type Role = "user" | "assistant" | "system";

export type MessageAttachment = {
  name: string;
  contentType: string;
  preview?: string; // data URL for images
  fileId?: string;
};

export type ChatMessage = {
  id: string;
  role: Role;
  content: string;
  timestamp: string;
  isStreaming?: boolean;
  error?: string;
  attachments?: MessageAttachment[];
};

export type ChatThread = {
  id: string;
  title: string;
  updatedAt: string;
};

export type ModelOption = {
  id: string;
  label: string;
  badge: string;
};

export type ChatSettingsState = {
  model: string;
  temperature: number;
  maxTokens: number;
  systemPrompt: string;
  streaming: boolean;
  markdown: boolean;
  syntaxHighlight: boolean;
};
