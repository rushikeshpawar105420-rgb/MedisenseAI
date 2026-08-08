import { TrendingUp, TrendingDown } from 'lucide-react'
import type { TopFeature } from '../types'

interface ShapFactorListProps {
  features: TopFeature[]
  compact?: boolean
}

export default function ShapFactorList({ features, compact = false }: ShapFactorListProps) {
  if (!features || features.length === 0) return null

  return (
    <div className={compact ? 'space-y-1' : 'space-y-2'}>
      {features.map((f, idx) => {
        const isUp = f.direction === 'up'
        const impactColor = f.is_abnormal ? 'text-red-600' : 'text-gray-500'
        const barWidth = Math.min(Math.abs(f.shap_impact) * 100, 100)

        return (
          <div
            key={`${f.raw_feature_name}-${idx}`}
            className={
              compact
                ? 'flex items-center justify-between text-xs py-1'
                : 'flex items-center justify-between py-2 px-3 rounded-lg bg-gray-50 border border-gray-100'
            }
          >
            <div className="flex items-center gap-2 min-w-0">
              {isUp ? (
                <TrendingUp className={`w-3.5 h-3.5 flex-shrink-0 ${impactColor}`} />
              ) : (
                <TrendingDown className={`w-3.5 h-3.5 flex-shrink-0 ${impactColor}`} />
              )}
              <div className="min-w-0">
                <span className={compact ? 'font-medium text-gray-700' : 'font-semibold text-gray-800'}>
                  {f.clinical_name}
                </span>
                {!compact && (
                  <span className="text-gray-400 ml-1.5 text-xs">
                    ({f.value}{f.unit} · normal: {f.normal_range})
                  </span>
                )}
              </div>
            </div>

            <div className="flex items-center gap-2 flex-shrink-0">
              {!compact && (
                <div className="w-16 h-1.5 rounded-full bg-gray-200 overflow-hidden">
                  <div
                    className={isUp ? 'h-full bg-red-400' : 'h-full bg-blue-400'}
                    style={{ width: `${barWidth}%` }}
                  />
                </div>
              )}
              <span className={`text-xs font-semibold ${impactColor}`}>
                {isUp ? '+' : ''}{f.shap_impact.toFixed(2)}
              </span>
            </div>
          </div>
        )
      })}
    </div>
  )
}
