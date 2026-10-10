export default function RiskBadge({ risk }: { risk: string }) {
  const styles: Record<string, string> = {
    LOW:      'bg-green-100 text-green-800 border border-green-200',
    MEDIUM:   'bg-yellow-100 text-yellow-800 border border-yellow-200',
    HIGH:     'bg-orange-100 text-orange-800 border border-orange-200',
    CRITICAL: 'bg-red-100 text-red-800 border border-red-200 animate-pulse',
  }
  return (
    <span className={"text-xs font-semibold px-2 py-1 rounded-full " + (styles[risk] ?? styles.LOW)}>
      {risk}
    </span>
  )
}
