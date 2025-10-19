/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        'dark-bg': '#0f0f23',
        'dark-card': '#1a1a2e',
        'dark-sidebar': '#16213e',
        'purple-primary': '#6366f1',
        'purple-secondary': '#8b5cf6',
      }
    },
  },
  plugins: [],
}
