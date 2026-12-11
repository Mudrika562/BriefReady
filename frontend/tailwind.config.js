/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,ts,jsx,tsx}'],
  theme: {
    extend: {
      fontFamily: {
        sans: ['"Plus Jakarta Sans"', 'system-ui', 'sans-serif'],
        serif: ['"Instrument Serif"', 'Georgia', 'serif'],
        mono: ['"JetBrains Mono"', 'monospace'],
      },
      colors: {
        canvas: '#FAF9F5',
        surface: '#FFFFFF',
        stoneBorder: '#E5E1D8',
        ink: '#1A211E',
        mutedInk: '#5B635E',
        olive: {
          DEFAULT: '#7A6848',
          light: '#F3EFE6',
          dark: '#594B33',
        },
      },
    },
  },
  plugins: [],
}
