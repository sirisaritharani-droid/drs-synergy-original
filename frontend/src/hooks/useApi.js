import { useCallback, useEffect, useRef, useState } from 'react'
import { errorInfo } from '../services/api'

/** useApi(fn, deps): { data, loading, error, reload }. A 409 means "data not generated yet" (setup state), not a crash. */
export function useApi(fn, deps = [], { enabled = true } = {}) {
  const [state, setState] = useState({ data: null, loading: enabled, error: null })
  const alive = useRef(true)
  const run = useCallback(() => {
    if (!enabled) return
    setState((s) => ({ ...s, loading: true, error: null }))
    fn().then((data) => alive.current && setState({ data, loading: false, error: null }))
      .catch((e) => alive.current && setState({ data: null, loading: false, error: errorInfo(e) }))
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [...deps, enabled])
  useEffect(() => { alive.current = true; run(); return () => { alive.current = false } }, [run])
  return { ...state, reload: run }
}
