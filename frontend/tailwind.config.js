/** @type {import('tailwindcss').Config} */
export default {
  content: ['./index.html', './src/**/*.{js,jsx}'],
  theme: {
    extend: {
      fontFamily: { sans: ['Inter', 'ui-sans-serif', 'system-ui', 'sans-serif'], mono: ['JetBrains Mono', 'ui-monospace', 'monospace'] },
      colors: {
        navy: { 950: '#050b18', 900: '#081226', 850: '#0a1730', 800: '#0d1d3d', 700: '#142a52', 600: '#1d3a6b' },
        accent: { DEFAULT: '#22d3ee', soft: '#67e8f9', deep: '#0891b2' },
      },
      boxShadow: { glow: '0 0 0 1px rgba(34,211,238,.25), 0 8px 30px rgba(34,211,238,.08)' },
      keyframes: { fadeUp: { from: { opacity: 0, transform: 'translateY(8px)' }, to: { opacity: 1, transform: 'none' } } },
      animation: { fadeUp: 'fadeUp .35s ease-out both' },
    },
  },
  plugins: [],
}
