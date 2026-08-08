/**
 * DoctorRiskBadge.tsx
 * ====================
 * Colour-coded risk badge consistent with existing RiskBadge.tsx.
 * Accepts an optional `size` prop for the table vs. card contexts.
 */

import type { RiskLevel } from '../../types/doctor'

interface Props {
  risk: RiskLevel | string | null | undefined
  size?: 'sm' | 'md'
}

const STYLES: Record<string, string> = {
  LOW:      'bg-green-100 text-green-800 border border-green-200',
  MEDIUM:   'bg-yellow-100 text-yellow-800 border border-yellow-200',
  HIGH:     'bg-orange-100 text-orange-800 border border-orange-200',
  CRITICAL: 'bg-red-100 text-red-800 border border-red-200 animate-pulse',
}

export default function DoctorRiskBadge({ risk, size = 'sm' }: Props) {
  const key   = (risk ?? 'LOW').toUpperCase()
  const style = STYLES[key] ?? STYLES.LOW
  const px    = size === 'md' ? 'px-3 py-1 text-sm' : 'px-2 py-0.5 text-xs'

  return (
    <span className={`font-semibold rounded-full ${px} ${style}`}>
      {risk ?? 'N/A'}
    </span>
  )
}