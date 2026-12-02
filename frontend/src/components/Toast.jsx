import { createContext, useCallback, useContext, useState } from 'react'
import { CheckCircle2, XCircle, Info, X } from 'lucide-react'

const Ctx = createContext({ toast: () => {} })
export const useToast = () => useContext(Ctx)

export function ToastProvider({ children }) {
  const [items, setItems] = useState([])
  const toast = useCallback((message, kind = 'info') => {
    const id = Math.random().toString(36).slice(2)
    setItems((s) => [...s, { id, message, kind }])
    setTimeout(() => setItems((s) => s.filter((t) => t.id !== id)), kind === 'error' ? 7000 : 3500)
  }, [])
  const Icon = { success: CheckCircle2, error: XCircle, info: Info }
  const tone = { success: 'text-emerald-300', error: 'text-rose-300', info: 'text-accent' }
  return (
    <Ctx.Provider value={{ toast }}>
      {children}
      <div aria-live="polite" className="fixed bottom-4 right-4 z-50 flex w-[min(92vw,22rem)] flex-col gap-2">
        {items.map((t) => { const I = Icon[t.kind]; return (
          <div key={t.id} className="card flex items-start gap-3 !rounded-xl p-3 animate-fadeUp"><I size={18} className={`mt-0.5 shrink-0 ${tone[t.kind]}`} /><div className="flex-1 text-sm text-slate-100">{t.message}</div>
            <button aria-label="Dismiss" onClick={() => setItems((s) => s.filter((x) => x.id !== t.id))} className="text-slate-500 hover:text-white"><X size={14} /></button></div>) })}
      </div>
    </Ctx.Provider>
  )
}
