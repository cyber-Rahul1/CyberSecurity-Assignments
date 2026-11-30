/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cyber: {
          dark: '#080B12',
          surface: '#0E131F',
          card: '#141B2D',
          border: '#1F293D',
          cyan: '#00F0FF',
          emerald: '#10B981',
          muted: '#8E9BAE',
        }
      }
    },
  },
  plugins: [],
}
