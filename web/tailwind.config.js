/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        p1: '#DC2626',
        p2: '#EA580C',
        p3: '#CA8A04',
        p4: '#16A34A',
        p5: '#2563EB',
      }
    },
  },
  plugins: [],
}