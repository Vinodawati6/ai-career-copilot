/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        display: ["Plus Jakarta Sans", "Inter", "sans-serif"],
        mono: ["JetBrains Mono", "monospace"],
      },
      colors: {
        navy: {
          950: "#050814",
          900: "#090F24",
          800: "#0F172A",
          700: "#17213B",
        },
      },
      boxShadow: {
        glow: "0 0 40px -10px rgba(124, 58, 237, 0.35)",
        "glow-blue": "0 0 40px -10px rgba(59, 130, 246, 0.35)",
      },
    },
  },
  plugins: [],
};
