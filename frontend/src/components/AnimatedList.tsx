import { motion, AnimatePresence } from "framer-motion";
import { ReactNode } from "react";
import { cn } from "../lib/utils";

export function AnimatedList({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("flex flex-col gap-4", className)}>
      <AnimatePresence>
        {children}
      </AnimatePresence>
    </div>
  );
}
