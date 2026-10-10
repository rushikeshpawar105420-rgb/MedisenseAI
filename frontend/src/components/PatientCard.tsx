import type { Patient, RiskLevel } from '../types'

interface PatientCardProps {
  patient: Patient
  risk: RiskLevel
  probability: number
  onClick: () => void
}

export default function PatientCard({ patient, risk, probability, onClick }: PatientCardProps) {
  const isCritical = risk === 'CRITICAL'
  const isHigh = risk === 'HIGH'
  const isMedium = risk === 'MEDIUM'

  const badgeClass = isCritical ? 'bg-red-100 text-red-800 border border-red-200 animate-pulse' :
    isHigh ? 'bg-orange-100 text-orange-800 border border-orange-200' :
    isMedium ? 'bg-yellow-100 text-yellow-800 border border-yellow-200' :
    'bg-green-100 text-green-800 border border-green-200'

  const probColor = isCritical ? 'text-red-600' :
    isHigh ? 'text-orange-500' :
    isMedium ? 'text-yellow-600' : 'text-green-600'

  const barColor = isCritical ? 'bg-red-500' :
    isHigh ? 'bg-orange-400' :
    isMedium ? 'bg-yellow-400' : 'bg-green-400'

  return (
    <div
      onClick={onClick}
      className={"bg-white rounded-xl border p-4 cursor-pointer hover:shadow-md transition-shadow " + (isCritical ? 'border-red-300 shadow-red-100 shadow-md' : 'border-gray-200')}
    >
      <div className="flex justify-between items-start mb-2">
        <div>
          <p className="text-xs text-gray-400">{patient.bed_number} · {patient.ward}</p>
          <p className="font-semibold text-gray-800 mt-0.5">{patient.name}</p>
          <p className="text-xs text-gray-500">{patient.diagnosis}</p>
        </div>
        <span className={"text-xs font-semibold px-2 py-1 rounded-full " + badgeClass}>{risk}</span>
      </div>
      <div className="mt-3 pt-3 border-t border-gray-100">
        <div className="flex justify-between items-center">
          <span className="text-xs text-gray-400">Sepsis probability</span>
          <span className={"text-sm font-bold " + probColor}>{(probability * 100).toFixed(1)}%</span>
        </div>
        <div className="mt-1.5 h-1.5 bg-gray-100 rounded-full overflow-hidden">
          <div className={"h-full rounded-full transition-all " + barColor} style={{ width: (probability * 100) + '%' }} />
        </div>
      </div>
      <p className="text-xs text-gray-400 mt-2">Age {patient.age} · {patient.gender}</p>
    </div>
  )
}
