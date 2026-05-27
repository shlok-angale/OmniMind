import { useEffect, useState } from "react";
import { cn } from "../lib/utils";

export function DecryptedText({ 
  text, 
  speed = 40, 
  className,
  delay = 0 
}: { 
  text: string; 
  speed?: number; 
  className?: string;
  delay?: number;
}) {
  const [displayText, setDisplayText] = useState("");
  
  useEffect(() => {
    let timeoutId: NodeJS.Timeout;
    let intervalId: NodeJS.Timeout;
    
    timeoutId = setTimeout(() => {
      let iteration = 0;
      const letters = "ABCDEFGHIJKLMNOPQRSTUVWXYZabcdefghijklmnopqrstuvwxyz0123456789!@#$%^&*()";
      
      intervalId = setInterval(() => {
        setDisplayText(() => 
          text
            .split("")
            .map((letter, index) => {
              if (index < iteration || letter === " ") {
                return text[index];
              }
              return letters[Math.floor(Math.random() * letters.length)];
            })
            .join("")
        );
        if (iteration >= text.length) {
          clearInterval(intervalId);
        }
        iteration += 1 / 3;
      }, speed);
    }, delay);

    return () => {
      clearTimeout(timeoutId);
      clearInterval(intervalId);
    };
  }, [text, speed, delay]);

  return <span className={cn("font-mono", className)}>{displayText}</span>;
}
