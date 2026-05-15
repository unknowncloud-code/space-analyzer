/** @type {import('tailwindcss').Config} */

export default {
  darkMode: "class",
  content: ["./index.html", "./src/**/*.{js,ts,jsx,tsx}"],
  theme: {
    container: {
      center: true,
    },
    extend: {
      colors: {
        navy: {
          50: '#E8ECF2',
          100: '#C5D5E4',
          200: '#8FA9C4',
          300: '#5A7DA4',
          400: '#2E5078',
          500: '#1B2A4A',
          600: '#162240',
          700: '#111A33',
          800: '#0C1226',
          900: '#070A19',
        },
        amber: {
          50: '#FDF6E8',
          100: '#FAECC5',
          200: '#F5D88A',
          300: '#E8A838',
          400: '#D4922A',
          500: '#B87A1E',
          600: '#9A6418',
          700: '#7C4E12',
          800: '#5E3A0D',
          900: '#402608',
        },
        slate: {
          warm: '#6B7B8D',
        },
        cream: '#F5F3EF',
      },
      fontFamily: {
        serif: ['"Noto Serif SC"', 'Georgia', 'serif'],
        sans: ['"Noto Sans SC"', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
};
