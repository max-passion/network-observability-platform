/** @type {import('tailwindcss').Config} */
export default {
  content: ["./index.html", "./src/**/*.{ts,tsx}"],
  theme: {
    extend: {
      colors: {
        bg: "#f4f7f9",
        panel: "#ffffff",
        ink: "#111827",
        ok: "#22c55e",
        warn: "#f59e0b",
        bad: "#ef4444"
      }
    }
  },
  plugins: []
}
