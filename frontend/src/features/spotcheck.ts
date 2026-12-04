import { api } from '../services/apiClient'

export type CheckState = 'flagged' | 'clear' | 'inconclusive' | 'unavailable' | 'not_applicable'
export type Verdict = 'LIKELY_FAKE' | 'NO_SIGN_OF_MANIPULATION' | 'INCONCLUSIVE'
export interface Check { id: string; label: string; state: CheckState; why: string; score?: number; threshold?: number; frames_scored?: number; flagged_fraction?: number; confidence?: number; offset_ms?: number }
export interface Reliability { sets: number; items: number; tpr: number; fpr: number; auc_range: [number, number] }
export interface SpotResult {
  sha256: string; file_name: string; verdict: Verdict; verdict_text: string; reasons: string[]; checks: Check[]; elapsed_s: number; privacy: string
  media: { kind: 'image' | 'video' | 'audio'; format: string; duration_s: number | null; width: number | null; height: number | null; has_audio: boolean }
  reliability: Record<string, Reliability | null>
}
export type Decision = 'confirmed_fraud' | 'escalated' | 'genuine'
export interface Safeguard { id: string; title: string; ok: boolean; evidence: string }
export interface SetMetrics { title: string; n: number; n_real: number; n_fake: number; auc: number | null; tpr?: number; fpr?: number; accuracy?: number; balanced_accuracy?: number; inconclusive: number | null; worst_misses: { file: string; score: number }[]; worst_false_alarms: { file: string; score: number }[] }
export interface Accuracy {
  generated_at: string; code_commit: string; machine: string
  detectors: {
    face_deepfake?: { model: string; threshold: number; trained_on?: string; sets: Record<string, SetMetrics>; summary: Reliability; held_out_dataset?: Record<string, { n: number; auc?: number | null; tpr?: number; fpr?: number }> }
    voice?: { model: string; threshold: number; trained_on?: string; sets: Record<string, SetMetrics>; summary: Reliability }
    face_match?: { title: string; people: number; start_photos_accepted: number; genuine_pairs: number; impostor_pairs: number; threshold: number; genuine_accepted: number; impostors_accepted: number; auc: number }
    iris?: { title: string; verdicts: Record<string, Record<string, number>>; note: string }
    lipsync?: { title: string; clips: number; conditions: Record<string, { n: number; verdicts: Record<string, number>; confidence_median: number | null; confidence_range: [number, number] | null; flagged_rate: number | null }> }
  }
}

export const spotcheck = {
  run(file: File) { const f = new FormData(); f.append('file', file, file.name); return api<SpotResult>('/api/v1/spot-check', { method: 'POST', body: f }, { timeoutMs: 180_000 }) },
  decide(sha256: string, decision: Decision, note = '') { return api<{ recorded: boolean; meaning: string; by: string }>('/api/v1/spot-check/decision', { method: 'POST', body: JSON.stringify({ sha256, decision, note }) }) },
  safeguards() { return api<{ checked_at: string; all_ok: boolean; items: Safeguard[] }>('/api/v1/safeguards') },
  accuracy() { return api<Accuracy>('/api/v1/accuracy') },
}
export const pct = (x: number | null | undefined, d = 0) => (x == null ? '–' : `${(x * 100).toFixed(d)}%`)
