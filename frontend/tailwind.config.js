/** @type {import('tailwindcss').Config} */
export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        omni: {
          bg: "#030303",
          panel: "rgba(10, 15, 30, 0.6)",
          accent: "#5eead4",
          glow: "#7c8cff",
        },
      },
      boxShadow: {
        glass: "0 8px 32px 0 rgba(0, 0, 0, 0.37), inset 0 1px 0 rgba(255,255,255,0.05)",
        neon: "0 0 10px rgba(94, 234, 212, 0.5), 0 0 20px rgba(94, 234, 212, 0.3)",
      },
      animation: {
        pulseGlow: "pulseGlow 2.2s ease-in-out infinite",
        rainbow: "rainbow 4s linear infinite",
        gradientShift: "gradientShift 10s ease infinite",
      },
      keyframes: {
        pulseGlow: {
          "0%,100%": { boxShadow: "0 0 0 0 rgba(94,234,212,0.15)" },
          "50%": { boxShadow: "0 0 0 8px rgba(124,140,255,0.08)" },
        },
        rainbow: {
          "0%": { filter: "hue-rotate(0deg)" },
          "100%": { filter: "hue-rotate(360deg)" },
        },
        gradientShift: {
          "0%, 100%": { backgroundPosition: "0% 50%" },
          "50%": { backgroundPosition: "100% 50%" },
        }
      },
    },
  },
  plugins: [],
};
