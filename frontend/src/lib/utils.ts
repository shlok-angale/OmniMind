import { clsx, type ClassValue } from "clsx";
import { twMerge } from "tailwind-merge";

export function cn(...inputs: ClassValue[]) {
  return twMerge(clsx(inputs));
}

export const estimateTokens = (text: string) => Math.max(1, Math.ceil(text.length / 4));

export const formatDateGroup = (isoDate: string) => {
  const now = new Date();
  const date = new Date(isoDate);
  const diff = Math.floor((+now - +date) / (1000 * 60 * 60 * 24));
  if (diff <= 0) return "Today";
  if (diff === 1) return "Yesterday";
  if (diff <= 7) return "Last 7 Days";
  return "Older";
};
