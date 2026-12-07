/** @type {import('tailwindcss').Config} */
module.exports = {
  darkMode: 'class',
  content: [
    "./src/pages/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/components/**/*.{js,ts,jsx,tsx,mdx}",
    "./src/app/**/*.{js,ts,jsx,tsx,mdx}",
  ],
  theme: {
    extend: {
      fontFamily: {
        sans: ['var(--font-display)', 'Inter', 'system-ui', 'sans-serif'],
        display: ['var(--font-display)', 'Inter', 'system-ui', 'sans-serif'],
        mono: ['var(--font-mono-jb)', 'Consolas', 'monospace'],
      },
      colors: {
        slate: {
          50: '#fafafa',
          100: '#f4f4f5',
          200: '#e4e4e7',
          300: '#d4d4d8',
          400: '#a1a1aa',
          500: '#71717a',
          600: '#52525b',
          700: '#27272a',
          800: '#18181b',
          900: '#09090b',
          950: '#000000',
        },
        idle: 'var(--color-idle)',
        working: 'var(--color-working)',
        pass: 'var(--color-pass)',
        fail: 'var(--color-fail)',
        approval: 'var(--color-approval)',
        accent: {
          DEFAULT: 'var(--accent-primary)',
          primary: 'var(--accent-primary)',
          secondary: 'var(--accent-secondary)',
          soft: 'var(--accent-soft)',
          hover: 'var(--accent-hover)',
          strong: 'var(--accent-strong)',
          contrast: 'var(--accent-contrast)',
          ring: 'var(--focus-ring)',
        },
        status: {
          pass: { DEFAULT: 'var(--color-pass)', soft: 'var(--status-pass-soft)' },
          fail: { DEFAULT: 'var(--color-fail)', soft: 'var(--status-fail-soft)' },
          working: { DEFAULT: 'var(--color-working)', soft: 'var(--status-working-soft)' },
          approval: { DEFAULT: 'var(--color-approval)', soft: 'var(--status-approval-soft)' },
        },
        surface: {
          50: '#fafafa',
          100: '#f4f4f5',
          800: '#18181b',
          900: '#09090b',
          950: '#000000',
        }
      },
    },
  },
  plugins: [],
};
