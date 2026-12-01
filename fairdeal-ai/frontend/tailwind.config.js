/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    extend: {
      colors: {
        aubergine: "#302238",
        champagne: "#E8CDAA",
        porcelain: "#F3E8E1",
        mauve: "#B68AA5",
        terracotta: "#D9826B",
        lavender: "#82758C",
      },
      fontFamily: {
        sans: ["Inter", "system-ui", "-apple-system", "sans-serif"],
        mono: ["JetBrains Mono", "ui-monospace", "SFMono-Regular", "monospace"],
      },
    },
  },
  plugins: [],
};
