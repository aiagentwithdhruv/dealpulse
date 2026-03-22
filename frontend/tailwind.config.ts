import type { Config } from 'tailwindcss'

const config: Config = {
  content: [
    './pages/**/*.{js,ts,jsx,tsx,mdx}',
    './components/**/*.{js,ts,jsx,tsx,mdx}',
    './app/**/*.{js,ts,jsx,tsx,mdx}',
  ],
  theme: {
    extend: {
      colors: {
        brand: {
          DEFAULT: '#0A66C2',
          hover: '#004182',
        },
        surface: '#FFFFFF',
        bg: '#F3F6F8',
        border: '#E5E7EB',
        'text-primary': '#111827',
        'text-muted': '#6B7280',
        success: '#057642',
        warning: '#B45309',
        error: '#B91C1C',
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', 'sans-serif'],
      },
      fontSize: {
        'page-title': ['30px', { lineHeight: '1.2', fontWeight: '700' }],
        'section-header': ['22px', { lineHeight: '1.3', fontWeight: '600' }],
        'card-title': ['17px', { lineHeight: '1.4', fontWeight: '600' }],
        'body': ['15px', { lineHeight: '1.5', fontWeight: '400' }],
        'caption': ['12px', { lineHeight: '1.4', fontWeight: '400' }],
      },
      borderRadius: {
        'card': '8px',
      },
      transitionDuration: {
        'fast': '100ms',
        'normal': '150ms',
      },
    },
  },
  plugins: [],
}

export default config
