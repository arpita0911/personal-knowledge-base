import type { Arm } from '../api/types.ts'

export const ARM_NAMES: Record<Arm, string> = {
  A0: 'Dense',
  A1: 'Hybrid',
  A2: 'Hybrid + rerank',
  A3: 'Evidence-aware',
}
