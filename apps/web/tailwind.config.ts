import type { Config } from 'tailwindcss';

const config: Config = {
  darkMode: 'class',
  content: ['./app/**/*.{ts,tsx}', './components/**/*.{ts,tsx}', './lib/**/*.{ts,tsx}'],
  theme: {
    extend: {
      colors: {
        // Dark base
        'bg-base': '#0A0A0B',
        'bg-elevated': '#141417',
        'bg-overlay': '#1C1C21',
        'border-subtle': '#26262C',
        'border-default': '#33333A',
        'text-primary': '#F5F5F7',
        'text-secondary': '#A8A8B0',
        'text-muted': '#6F6F78',
        // Bright highlight (Amber-Yellow)
        accent: {
          DEFAULT: '#FFC233',
          hover: '#FFCB52',
          muted: '#7A5C0F',
        },
        success: '#3DDC84',
        warning: '#FFB347',
        danger: '#FF5C5C',
        info: '#5CA8FF',
      },
      fontFamily: {
        sans: ['Inter', '-apple-system', 'BlinkMacSystemFont', 'sans-serif'],
        mono: ['JetBrains Mono', 'Menlo', 'monospace'],
      },
    },
  },
  plugins: [],
};

export default config;
