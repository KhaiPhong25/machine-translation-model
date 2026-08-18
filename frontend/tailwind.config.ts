import type { Config } from "tailwindcss";

const config: Config = {
  content: ["./app/**/*.{ts,tsx}", "./components/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        ink: "#172033",
        muted: "#657086",
        primary: "#0758cc",
        navy: "#073b8f",
        cyan: "#08a9c2",
        canvas: "#f6f8fb",
        line: "#dde3eb"
      },
      boxShadow: {
        card: "0 8px 30px rgba(27, 45, 75, 0.08)",
        modal: "0 24px 80px rgba(7, 27, 62, 0.22)"
      }
    }
  },
  plugins: []
};

export default config;
