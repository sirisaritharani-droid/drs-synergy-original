import { describe, it, expect, vi, beforeEach } from 'vitest'
import { render, screen, waitFor, fireEvent } from '@testing-library/react'
import { MemoryRouter } from 'react-router-dom'
import { ToastProvider } from '../components/Toast'

vi.mock('../services/api', async () => {
  const actual = await vi.importActual('../services/api')
  const cache = {}
  const api = new Proxy({ downloadUrl: () => '/d', structureUrl: () => '/s.svg', figureUrl: () => '/f.png', __cache: cache }, { get: (t, k) => (k in t ? t[k] : (cache[k] ||= vi.fn(() => new Promise(() => {})))) })
  return { ...actual, api }
})
import { api } from '../services/api'
import Dashboard from '../pages/Dashboard'
import DatasetExplorer from '../pages/DatasetExplorer'
import PredictionLab from '../pages/PredictionLab'
import ExplainableAI from '../pages/ExplainableAI'
import ModelComparison from '../pages/ModelComparison'
import BiologicalInsights from '../pages/BiologicalInsights'
import Workflow from '../pages/Workflow'
import Reports from '../pages/Reports'
import About from '../pages/About'
import Landing from '../pages/Landing'

const wrap = (ui) => render(<MemoryRouter><ToastProvider>{ui}</ToastProvider></MemoryRouter>)
const net = () => Promise.reject({ code: 'ERR_NETWORK' })
const setup = () => Promise.reject({ response: { status: 409, data: { detail: { code: 'data_not_available', message: 'Not generated yet' } } } })

describe('pages', () => {
  beforeEach(() => { Object.values(api.__cache).forEach((f) => f.mockReset().mockImplementation(() => new Promise(() => {}))) })

  it('About renders static content incl. limitations', () => { wrap(<About />); expect(screen.getByText(/Limitations/)).toBeInTheDocument(); expect(screen.getByText(/not evidence|few cell lines/i)).toBeTruthy() })
  it('Landing renders hero + works with backend down', async () => { api.dashboard.mockImplementation(net); wrap(<Landing />); expect(screen.getAllByText(/Explainable AI/).length).toBeGreaterThan(0); expect(screen.getAllByText(/Get Started/).length).toBeGreaterThan(0) })

  it('Dashboard shows a clear error when backend is unreachable', async () => { api.dashboard.mockImplementation(net); wrap(<Dashboard />); await waitFor(() => expect(screen.getByRole('alert')).toHaveTextContent(/Cannot reach the backend/)) })
  it('Dashboard shows setup state when data is missing', async () => { api.dashboard.mockImplementation(setup); wrap(<Dashboard />); await waitFor(() => expect(screen.getByText(/Data not available yet/)).toBeInTheDocument()) })

  it('Workflow lists stages with statuses', async () => {
    api.workflow.mockResolvedValue({ stages: [{ step: 1, name: 'Raw datasets', state: 'done', detail: 'ok' }, { step: 2, name: 'LINCS gene-expression processing', state: 'pending', detail: 'run src/14' }], pipeline: {} })
    wrap(<Workflow />); await waitFor(() => expect(screen.getByText('Raw datasets')).toBeInTheDocument()); expect(screen.getByText('pending')).toBeInTheDocument()
  })

  it('Reports: empty states, no fake data', async () => {
    api.reportCatalog.mockResolvedValue([{ type: 'metrics', label: 'Model evaluation metrics', formats: ['csv'], available: false }])
    api.history.mockResolvedValue({ total: 0, items: [] }); api.figures.mockResolvedValue([])
    wrap(<Reports />); await waitFor(() => expect(screen.getByText('not generated yet')).toBeInTheDocument()); expect(screen.getByText(/No predictions yet/)).toBeInTheDocument(); expect(screen.getByText(/No figures generated/)).toBeInTheDocument()
  })

  it('Model comparison empty state when no benchmark', async () => {
    api.metrics.mockResolvedValue({ available: false, rows: [], external_validation: { available: false } }); wrap(<ModelComparison />)
    await waitFor(() => expect(screen.getByText(/No benchmark results yet/)).toBeInTheDocument())
  })
  it('Model comparison shows table and external-validation empty state', async () => {
    const row = (config, model, rmse) => ({ split: 'pair_group', config, model, model_label: model.toUpperCase(), n_folds: 3, RMSE: rmse, RMSE_sd: 0.1, MAE: 1, R2: 0.5, Pearson: 0.7, Spearman: 0.7, AUC: null, 'Precision@5%': null })
    api.metrics.mockResolvedValue({ available: true, rows: [row('multimodal', 'xgb', 3.4), row('drs_shuffled', 'xgb', 3.8)], external_validation: { available: false, reason: 'No independent external dataset' } })
    api.oof.mockResolvedValue({ points: [{ actual: 1, predicted: 2 }, { actual: 3, predicted: 2.5 }] })
    wrap(<ModelComparison />); await waitFor(() => expect(screen.getByText(/Full results table/)).toBeInTheDocument()); expect(screen.getByText(/No independent external dataset/)).toBeInTheDocument(); expect(screen.getAllByText(/3\.40/).length).toBeGreaterThan(0)
  })

  it('Dataset explorer: missing dataset shows setup message', async () => {
    api.datasetsSummary.mockResolvedValue({ datasets: [{ key: 'drugcomb', label: 'DrugComb', available: false, file: 'data/x.csv', description: '' }], integration: null, lincs_verification: null })
    wrap(<DatasetExplorer />); await waitFor(() => expect(screen.getByText(/DrugComb is not available/)).toBeInTheDocument()); expect(screen.getByText(/Integration statistics not generated yet/)).toBeInTheDocument()
  })
  it('Dataset explorer renders records', async () => {
    api.datasetsSummary.mockResolvedValue({ datasets: [{ key: 'drugcomb', label: 'DrugComb', available: true, rows: 2, columns: 2, size_mb: 0.1, file: 'f', description: 'd' }], integration: null, lincs_verification: null })
    api.records.mockResolvedValue({ total: 2, page: 1, page_size: 15, columns: ['drug_row', 'S'], hidden_columns: 0, rows: [{ drug_row: 'aspirin', S: 3.5 }, { drug_row: 'x', S: null }] })
    api.datasetDescribe.mockResolvedValue({ rows: 2, columns: [{ name: 'S', dtype: 'float64', missing: 1, missing_pct: 50, n_unique: 1 }], total_missing: 1 })
    wrap(<DatasetExplorer />); await waitFor(() => expect(screen.getByText('aspirin')).toBeInTheDocument()); expect(screen.getByText('3.500')).toBeInTheDocument()
  })

  it('Prediction lab: no models -> setup message', async () => {
    api.drugs.mockResolvedValue([]); api.cellLines.mockResolvedValue([]); api.models.mockResolvedValue({ models: [], availability: [] }); api.history.mockResolvedValue({ total: 0, items: [] })
    wrap(<PredictionLab />); await waitFor(() => expect(screen.getByText(/No trained models yet/)).toBeInTheDocument())
  })
  it('Prediction lab: predicts and shows interval, threshold, explanation and training-data warning', async () => {
    api.drugs.mockResolvedValue([{ key: 'a', name: 'DrugA', n_records: 5 }, { key: 'b', name: 'DrugB', n_records: 5 }]); api.cellLines.mockResolvedValue([{ key: 'C1', name: 'C1', n_records: 4 }])
    api.models.mockResolvedValue({ models: [], availability: [{ config: 'multimodal', label: 'Multimodal', models: [{ model: 'xgb', label: 'XGBoost', explain: 'shap' }] }] }); api.history.mockResolvedValue({ total: 0, items: [] })
    api.walkthrough.mockResolvedValue({ available: true, drug_a: 'a', drug_b: 'b', cell_line: 'C1', config: 'multimodal', model: 'xgb' })
    api.predict.mockResolvedValue({ id: 1, drug_a: 'a', drug_b: 'b', drug_a_name: 'DrugA', drug_b_name: 'DrugB', cell_line: 'C1', model_label: 'XGBoost', config_label: 'Multimodal', predicted: 7.5, lower: 2, upper: 13, uncertainty: { caveat: 'c' },
      interpretation: { threshold: 10, threshold_source: 'convention', at_or_above_threshold: false, summary: 'Predicted below the threshold, but the prediction interval includes the threshold, so the call is uncertain.', disclaimer: 'not clinical' }, in_training_data: true, observed: { synergy: 9, n_blocks: 1 }, observed_note: 'exists in training', cv: { pair_group: { RMSE: 3, R2: 0.4, Pearson: 0.6 } },
      explanation: { available: true, note: 'n', base_value: 1, prediction: 7.5, warning: 'associations, not causal', gene_contributions: [{ block: 'drs', feature: 'TP53', contribution: 1.2 }], drug_feature_contributions: [] } })
    wrap(<PredictionLab />); const btn = await screen.findByText(/Sample walkthrough/); fireEvent.click(btn)
    await waitFor(() => expect(screen.getByText('7.50')).toBeInTheDocument()); expect(screen.getByText(/uncertain/)).toBeInTheDocument(); expect(screen.getByText(/exists in training/)).toBeInTheDocument(); expect(screen.getByText(/not clinical/)).toBeInTheDocument(); expect(screen.getByText(/associations, not causal/)).toBeInTheDocument()
    expect(api.predict).toHaveBeenCalledWith(expect.objectContaining({ drug_a: 'a', drug_b: 'b', cell_line: 'C1' }))
  })
  it('Prediction lab: unsupported input error is shown', async () => {
    api.drugs.mockResolvedValue([{ key: 'a', name: 'DrugA', n_records: 5 }]); api.cellLines.mockResolvedValue([{ key: 'C1', name: 'C1', n_records: 4 }])
    api.models.mockResolvedValue({ models: [], availability: [{ config: 'ds', label: 'DS', models: [{ model: 'xgb', label: 'XGBoost' }] }] }); api.history.mockResolvedValue({ total: 0, items: [] })
    api.walkthrough.mockResolvedValue({ available: true, drug_a: 'a', drug_b: 'zzz', cell_line: 'C1', config: 'ds', model: 'xgb' })
    api.predict.mockRejectedValue({ response: { status: 422, data: { detail: { code: 'unsupported_input', message: 'No features for drug(s) zzz' } } } })
    wrap(<PredictionLab />); fireEvent.click(await screen.findByText(/Sample walkthrough/)); await waitFor(() => expect(screen.getAllByText(/No features for drug/).length).toBeGreaterThan(0))
  })

  it('Explainable AI: no models empty state', async () => { api.models.mockResolvedValue({ models: [], availability: [] }); api.history.mockResolvedValue({ total: 0, items: [] }); wrap(<ExplainableAI />); await waitFor(() => expect(screen.getByText(/No explainable models trained yet/)).toBeInTheDocument()) })
  it('Biological insights: enrichment empty state when no GMT', async () => {
    api.drugs.mockResolvedValue([{ key: 'a', name: 'DrugA', n_cells_drs: 8 }])
    api.genes.mockResolvedValue({ up: [{ gene: 'G1', value: 2 }], down: [{ gene: 'G2', value: -2 }] }); api.compare.mockResolvedValue({ spearman: 0.1, note: 'n', overlap_up: [], overlap_down: [] })
    api.response.mockResolvedValue({ n_cell_lines: 9, median_ln_ic50: 1, hist: [{ label: '1', count: 2 }], most_sensitive: [], most_resistant: [] })
    api.enrichment.mockResolvedValue({ available: false, reason: 'No pathway library found' }); api.heatmap.mockResolvedValue({ drugs: ['a'], genes: ['G1'], values: [[1]] }); api.recurrent.mockResolvedValue({ genes: [], n_drugs: 1, threshold: 2, note: 'n' })
    wrap(<BiologicalInsights />); await waitFor(() => expect(screen.getByText(/No pathway library installed/)).toBeInTheDocument())
  })
})
