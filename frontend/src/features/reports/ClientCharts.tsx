import { Bar, BarChart, Cell, Pie, PieChart, ResponsiveContainer, Tooltip, XAxis, YAxis } from 'recharts'
import { STAGE_COLORS } from '@/lib/constants'
import type { ManagerTable, StageColor } from '@/lib/types'
import { useRowLabel } from './ManagerTableCard'

// Distinct, calm hues for reasons; the "not set" slice stays grey.
const PALETTE = ['#f43f5e', '#f59e0b', '#8b5cf6', '#3b82f6', '#10b981', '#06b6d4', '#ec4899', '#84cc16', '#64748b']

const data = (table: ManagerTable, label: (r: ManagerTable['rows'][number]) => string) =>
  table.rows.filter((r) => r.kind === 'value' || r.kind === 'none').filter((r) => r.total > 0).map((r) => ({ name: label(r), value: r.total, row: r }))

/** Rejection reasons as a pie (3.2). */
export function ReasonsPie({ table }: { table: ManagerTable }) {
  const label = useRowLabel()
  const slices = data(table, label)
  if (!slices.length) return null
  return (
    <div className="h-56 px-4">
      <ResponsiveContainer>
        <PieChart>
          <Pie data={slices} dataKey="value" nameKey="name" innerRadius="45%" outerRadius="80%" paddingAngle={1} isAnimationActive={false}>
            {slices.map((s, i) => <Cell key={s.name} fill={s.row.kind === 'none' ? '#cbd5e1' : PALETTE[i % PALETTE.length]} />)}
          </Pie>
          <Tooltip formatter={(v: number, n: string) => [v, n]} />
        </PieChart>
      </ResponsiveContainer>
    </div>
  )
}

/** Stages as a funnel of horizontal bars in pipeline order, each in its stage colour (3.3). */
export function StageFunnel({ table }: { table: ManagerTable }) {
  const label = useRowLabel()
  const bars = table.rows.filter((r) => r.kind === 'value').map((r) => ({ name: label(r), value: r.total, color: STAGE_COLORS[(r.color ?? 'slate') as StageColor]?.hex }))
  if (!bars.some((b) => b.value > 0)) return null
  return (
    <div className="px-4" style={{ height: Math.max(160, bars.length * 30) }}>
      <ResponsiveContainer>
        <BarChart data={bars} layout="vertical" margin={{ left: 8, right: 16 }}>
          <XAxis type="number" hide allowDecimals={false} />
          <YAxis type="category" dataKey="name" width={150} tick={{ fontSize: 12 }} />
          <Tooltip />
          <Bar dataKey="value" radius={[0, 6, 6, 0]} isAnimationActive={false}>
            {bars.map((b) => <Cell key={b.name} fill={b.color} />)}
          </Bar>
        </BarChart>
      </ResponsiveContainer>
    </div>
  )
}
