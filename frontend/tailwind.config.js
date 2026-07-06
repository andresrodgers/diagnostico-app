/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        primary: {
          DEFAULT: '#0D3B5E',
          light: '#1a5280',
          dark: '#092a44',
        },
        accent: {
          DEFAULT: '#4A9CC7',
          light: '#6db4d9',
        },
        success: '#2AA040',
        warning: '#D97706',
        danger: '#DC2626',
      },
      fontFamily: {
        sans: ['Avenir LT Std', 'Inter', 'system-ui', 'sans-serif'],
      },
    },
  },
  plugins: [],
}

