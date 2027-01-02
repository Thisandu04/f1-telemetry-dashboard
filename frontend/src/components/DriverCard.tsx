import type { DriverTelemetry } from '../api/client'

function formatLap(seconds: number | null) {
  if (seconds === null) return 'n/a'
  const minutes = Math.floor(seconds / 60)
  return `${minutes}:${(seconds % 60).toFixed(3).padStart(6, '0')}`
}

export function DriverCard({ driver, fallback }: { driver: DriverTelemetry; fallback: string }) {
  return (
    <div
      className="rounded-xl border-l-4 bg-slate-900 p-4"
      style={{ borderColor: driver.team_color ?? fallback }}
    >
      <p className="text-2xl font-bold">{driver.code}</p>
      <p className="text-sm text-slate-400">{driver.team ?? 'Team unknown'}</p>
      <p className="mt-2 font-mono text-xl">{formatLap(driver.lap_time_s)}</p>
    </div>
  )
}