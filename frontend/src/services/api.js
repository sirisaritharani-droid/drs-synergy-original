import axios from 'axios'

export const API_BASE = (import.meta.env.VITE_API_URL || '/api').replace(/\/$/, '')
const http = axios.create({ baseURL: API_BASE, timeout: 120000 })

/** Turn any failure into { message, code, status } so every page can show a clear error. */
export function errorInfo(e) {
  const d = e?.response?.data?.detail
  if (d && typeof d === 'object') return { message: d.message || JSON.stringify(d), code: d.code, status: e.response.status }
  if (typeof d === 'string') return { message: d, status: e.response?.status }
  if (Array.isArray(d)) return { message: d.map((x) => x.msg).join('; '), status: 422 }
  if (e?.code === 'ERR_NETWORK' || !e?.response) return { message: 'Cannot reach the backend API. Is it running on port 8000?', code: 'network' }
  return { message: e.message || 'Unexpected error', status: e?.response?.status }
}

const get = (u, params) => http.get(u, { params }).then((r) => r.data)
const post = (u, body) => http.post(u, body).then((r) => r.data)

export const api = {
  health: () => get('/health'),
  dashboard: () => get('/dashboard/summary'),
  datasetsSummary: () => get('/datasets/summary'),
  datasetDescribe: (k) => get(`/datasets/${k}/describe`),
  datasetDistribution: (k, column) => get(`/datasets/${k}/distribution`, { column }),
  records: (params) => get('/datasets/records', params),
  drugs: () => get('/datasets/drugs'),
  cellLines: () => get('/datasets/cell-lines'),
  downloadUrl: (k) => `${API_BASE}/datasets/${k}/download`,
  structureUrl: (k) => `${API_BASE}/drugs/${encodeURIComponent(k)}/structure.svg`,
  models: () => get('/models'),
  metrics: (params) => get('/models/metrics', params),
  oof: (config, model) => get('/models/oof', { config, model }),
  shapGlobal: (id) => get(`/models/shap/${id}`),
  predict: (body) => post('/predict', body),
  explain: (body) => post('/explain', body),
  history: (limit = 50) => get('/predictions/history', { limit }),
  walkthrough: () => get('/walkthrough'),
  genes: (drug, kind = 'drs', n = 20) => get('/biology/genes', { drug, kind, n }),
  recurrent: () => get('/biology/recurrent'),
  heatmap: (drugs, kind = 'drs') => get('/biology/heatmap', { drugs: drugs.join(','), kind }),
  compare: (drug) => get('/biology/compare', { drug }),
  response: (drug) => get('/biology/response', { drug }),
  enrichment: (drug, kind = 'drs') => get('/biology/enrichment', { drug, kind }),
  workflow: () => get('/workflow/status'),
  reportCatalog: () => get('/reports/catalog'),
  figures: () => get('/figures'),
  figureUrl: (n) => `${API_BASE}/figures/${n}`,
  /** Download a generated report as a file (blob), surfacing JSON errors. */
  async download(type, params = {}) {
    try {
      const r = await http.get('/reports/export', { params: { type, ...params }, responseType: 'blob' })
      const cd = r.headers['content-disposition'] || ''
      const name = (cd.match(/filename=([^;]+)/) || [])[1] || `${type}.bin`
      const url = URL.createObjectURL(r.data)
      const a = document.createElement('a'); a.href = url; a.download = name.replace(/"/g, ''); document.body.appendChild(a); a.click(); a.remove(); URL.revokeObjectURL(url)
      return name
    } catch (e) {
      if (e?.response?.data instanceof Blob) {
        try { const j = JSON.parse(await e.response.data.text()); e.response.data = j } catch { /* ignore */ }
      }
      throw e
    }
  },
}
