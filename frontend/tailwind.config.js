export default {
  content: ["./index.html", "./src/**/*.{js,jsx}"],
  theme: {
    extend: {
      colors: {
        ink: { 950: "#050b1a", 900: "#08122a", 800: "#0c1a3a", 700: "#12254f", 600: "#1b3470" },
        brand: { DEFAULT: "#1593ff", soft: "#5db4ff" },
      },
      fontFamily: { sans: ["Inter", "ui-sans-serif", "system-ui", "Segoe UI", "sans-serif"] },
    },
  },
  plugins: [],
};
