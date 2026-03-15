/** @type {import('tailwindcss').Config} */
export default {
  content: [
    "./index.html",
    "./src/**/*.{js,ts,jsx,tsx}",
  ],
  theme: {
    extend: {
      colors: {
        cg: {
          cream:         '#FDF8E2',
          'cream-dark':  '#F5EDCA',
          pastel:        '#C4C3E3',
          'pastel-dark': '#A8A6D0',
          purple:        '#504E76',
          'purple-dark': '#3A3856',
          'purple-light':'#6B698F',
          sage:          '#A3B565',
          'sage-dark':   '#8A9B52',
          peach:         '#FCDD9D',
          'peach-dark':  '#F9CB72',
          orange:        '#F1642E',
          'orange-dark': '#D84E1A',
          'orange-light':'#F47F50',
        },
      },
      fontFamily: {
        sans: ['Inter', 'system-ui', '-apple-system', 'sans-serif'],
      },
      animation: {
        'slide-in-right': 'slideInRight 0.45s cubic-bezier(0.22, 1, 0.36, 1)',
        'slide-in-left':  'slideInLeft 0.45s cubic-bezier(0.22, 1, 0.36, 1)',
        'slide-out-right':'slideOutRight 0.45s cubic-bezier(0.22, 1, 0.36, 1)',
        'slide-out-left': 'slideOutLeft 0.45s cubic-bezier(0.22, 1, 0.36, 1)',
        'fade-in':        'fadeIn 0.3s ease',
        'count-up':       'countUp 0.6s ease',
        'pulse-soft':     'pulseSoft 2s ease-in-out infinite',
      },
      keyframes: {
        slideInRight:  { from: { transform: 'translateX(100%)', opacity: 0 }, to: { transform: 'translateX(0)', opacity: 1 } },
        slideInLeft:   { from: { transform: 'translateX(-100%)', opacity: 0 }, to: { transform: 'translateX(0)', opacity: 1 } },
        slideOutRight: { from: { transform: 'translateX(0)', opacity: 1 }, to: { transform: 'translateX(100%)', opacity: 0 } },
        slideOutLeft:  { from: { transform: 'translateX(0)', opacity: 1 }, to: { transform: 'translateX(-100%)', opacity: 0 } },
        fadeIn:        { from: { opacity: 0, transform: 'translateY(8px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        countUp:       { from: { opacity: 0, transform: 'translateY(12px)' }, to: { opacity: 1, transform: 'translateY(0)' } },
        pulseSoft:     { '0%,100%': { opacity: 1 }, '50%': { opacity: 0.6 } },
      },
      boxShadow: {
        'cg-card':   '0 2px 16px 0 rgba(80,78,118,0.10)',
        'cg-strong': '0 8px 32px 0 rgba(80,78,118,0.18)',
        'cg-orange': '0 4px 20px 0 rgba(241,100,46,0.25)',
      },
    },
  },
  plugins: [],
}
