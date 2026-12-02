/** Decorative illustration (cells, molecule, gene-expression strip, network). Purely visual - contains no data. */
export default function HeroArt() {
  const rng = (i) => ((Math.sin(i * 12.9898) * 43758.5453) % 1 + 1) % 1
  return (
    <svg viewBox="0 0 520 420" className="w-full" role="img" aria-label="Illustration of cancer cells, a drug molecule, gene expression and a neural network">
      <defs>
        <radialGradient id="cellg" cx="40%" cy="35%"><stop offset="0" stopColor="#67e8f9" stopOpacity=".55" /><stop offset="1" stopColor="#0891b2" stopOpacity=".12" /></radialGradient>
        <linearGradient id="line" x1="0" x2="1"><stop offset="0" stopColor="#22d3ee" stopOpacity="0" /><stop offset=".5" stopColor="#22d3ee" /><stop offset="1" stopColor="#a78bfa" stopOpacity=".6" /></linearGradient>
      </defs>
      {[[110, 110, 62], [210, 70, 38], [60, 215, 44], [190, 200, 70]].map(([x, y, r], i) => (
        <g key={i}><circle cx={x} cy={y} r={r} fill="url(#cellg)" stroke="#22d3ee" strokeOpacity=".5" /><circle cx={x + r * .18} cy={y - r * .1} r={r * .38} fill="#0d1d3d" stroke="#67e8f9" strokeOpacity=".5" /></g>))}
      <g transform="translate(330 70)" stroke="#67e8f9" fill="none" strokeWidth="2.2"><polygon points="40,0 80,23 80,69 40,92 0,69 0,23" /><polygon points="120,46 160,69 160,115 120,138 80,115 80,69" opacity=".85" />
        <line x1="40" y1="0" x2="40" y2="-24" /><circle cx="40" cy="-30" r="7" fill="#22d3ee" stroke="none" /><line x1="160" y1="69" x2="190" y2="52" /><circle cx="196" cy="48" r="7" fill="#a78bfa" stroke="none" /></g>
      <g transform="translate(40 300)">{Array.from({ length: 6 }).map((_, r) => Array.from({ length: 22 }).map((__, c) => { const v = rng(r * 31 + c * 7); return <rect key={`${r}-${c}`} x={c * 12} y={r * 12} width="10" height="10" rx="2" fill={v > .5 ? '#fb7185' : '#22d3ee'} opacity={0.15 + Math.abs(v - .5) * 1.6} /> }))}</g>
      <g stroke="url(#line)" strokeWidth="1.4" fill="none"><path d="M250 150 C 300 190 320 200 350 200" /><path d="M235 220 C 280 260 330 270 370 255" /><path d="M300 330 C 360 320 400 300 440 280" /></g>
      <g transform="translate(350 215)">{[0, 1, 2].map((i) => [0, 1, 2, 3].map((j) => <circle key={`${i}${j}`} cx={i * 50} cy={j * 34} r="6" fill="#0d1d3d" stroke="#22d3ee" />))}
        {[0, 1].flatMap((i) => [0, 1, 2, 3].flatMap((j) => [0, 1, 2, 3].map((k) => <line key={`${i}${j}${k}`} x1={i * 50 + 6} y1={j * 34} x2={(i + 1) * 50 - 6} y2={k * 34} stroke="#22d3ee" strokeOpacity=".18" />)))}</g>
    </svg>
  )
}
