import { motion } from "framer-motion";
import { cn } from "../lib/utils";
import { ReactNode } from "react";

export function AuroraBackground({ children, className }: { children: ReactNode; className?: string }) {
  return (
    <div className={cn("relative flex h-full w-full overflow-hidden bg-black", className)}>
      <div className="absolute inset-0 overflow-hidden pointer-events-none z-0">
        <motion.div
          animate={{
            transform: [
              "translate(0%, 0%) rotate(0deg) scale(1)",
              "translate(10%, -10%) rotate(90deg) scale(1.1)",
              "translate(-5%, 15%) rotate(180deg) scale(0.9)",
              "translate(5%, -5%) rotate(270deg) scale(1.05)",
              "translate(0%, 0%) rotate(360deg) scale(1)",
            ],
          }}
          transition={{ duration: 25, repeat: Infinity, ease: "linear" }}
          className="absolute -top-[50%] -left-[20%] h-[150%] w-[150%] opacity-30"
          style={{
            background: "radial-gradient(circle at 50% 50%, #1e1b4b 0%, transparent 50%)",
            filter: "blur(120px)",
          }}
        />
        <motion.div
          animate={{
            transform: [
              "translate(0%, 0%) rotate(360deg) scale(1)",
              "translate(-10%, 10%) rotate(270deg) scale(1.1)",
              "translate(15%, -5%) rotate(180deg) scale(0.9)",
              "translate(-5%, 5%) rotate(90deg) scale(1.05)",
              "translate(0%, 0%) rotate(0deg) scale(1)",
            ],
          }}
          transition={{ duration: 30, repeat: Infinity, ease: "linear" }}
          className="absolute -bottom-[50%] -right-[20%] h-[150%] w-[150%] opacity-30"
          style={{
            background: "radial-gradient(circle at 50% 50%, #083344 0%, transparent 50%)",
            filter: "blur(120px)",
          }}
        />
      </div>
      <div className="relative z-10 h-full w-full">{children}</div>
    </div>
  );
}
