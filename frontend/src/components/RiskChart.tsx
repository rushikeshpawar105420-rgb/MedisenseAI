import { LineChart, Line, XAxis, YAxis, Tooltip, ReferenceLine, ResponsiveContainer, CartesianGrid } from 'recharts'

// After backend fix, all ISO strings will end with 'Z'.
// new Date("...Z") is always parsed as UTC and displayed in local time by the browser.
// The parseUTC helper is kept for safety (handles legacy data without 'Z').

function parseUTC(isoString: string | null | undefined): Date | null {
  if (!isoString) return null
  // If no timezone indicator, treat as UTC (legacy rows before fix)
  const s = isoString.endsWith('Z') || isoString.includes('+') ? isoString : isoString + 'Z'
  return new Date(s)
}

function formatTime(isoString: string): string {
  const d = parseUTC(isoString)
  if (!d) return ''
  return d.toLocaleTimeString('en-IN', { hour: '2-digit', minute: '2-digit', hour12: false })
}

function formatFull(isoString: string): string {
  const d = parseUTC(isoString)
  if (!d) return ''
  return d.toLocaleString('en-IN')
}

interface RiskChartPoint {
  time: string
  probability: number
}

export default function RiskChart({ data }: { data: RiskChartPoint[] }) {
  if (!data || data.length === 0) return null

  return (
    <div>
      <p className="text-xs text-gray-400 mb-3">
        Showing {data.length} readings from{' '}
        <span className="font-medium text-gray-500">{formatFull(data[0]?.time)}</span>
        {' '}to{' '}
        <span className="font-medium text-gray-500">{formatFull(data[data.length - 1]?.time)}</span>
      </p>
      <ResponsiveContainer width="100%" height={220}>
        <LineChart data={data} margin={{ top: 5, right: 10, left: 0, bottom: 5 }}>
          <CartesianGrid strokeDasharray="3 3" stroke="#f0f0f0" />
          <XAxis
            dataKey="time"
            tickFormatter={formatTime}
            tick={{ fontSize: 10 }}
            interval="preserveStartEnd"
          />
          <YAxis
            domain={[0, 1]}
            tickFormatter={v => (v * 100).toFixed(0) + '%'}
            tick={{ fontSize: 10 }}
            width={40}
          />
          <Tooltip
            formatter={(v) => [(Number(v) * 100).toFixed(1) + '%', 'Sepsis Risk']}
            labelFormatter={(label) => 'Time: ' + formatFull(label)}
            contentStyle={{ fontSize: 12 }}
          />
          <ReferenceLine y={0.6} stroke="#f97316" strokeDasharray="4 4" label={{ value: 'HIGH 60%', fontSize: 9, fill: '#f97316' }} />
          <ReferenceLine y={0.8} stroke="#ef4444" strokeDasharray="4 4" label={{ value: 'CRITICAL 80%', fontSize: 9, fill: '#ef4444' }} />
          <Line
            type="monotone"
            dataKey="probability"
            stroke="#3b82f6"
            strokeWidth={2}
            dot={false}
            activeDot={{ r: 4, fill: '#3b82f6' }}
          />
        </LineChart>
      </ResponsiveContainer>
    </div>
  )
}
