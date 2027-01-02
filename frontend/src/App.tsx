import { useQuery } from '@tanstack/react-query'
import { useState } from 'react'
import { fetchComparison, fetchDrivers, fetchSessions } from './api/client'
import { DriverCard } from './components/DriverCard'
import { Select } from './components/Select'

export default function App() {
  const [sessionId, setSessionId] = useState('')
  const [d1, setD1] = useState('')
  const [d2, setD2] = useState('')

  const sessions = useQuery({ queryKey: ['sessions'], queryFn: fetchSessions })
  const drivers = useQuery({
    queryKey: ['drivers', sessionId],
    queryFn: () => fetchDrivers(sessionId),
    enabled: !!sessionId,
  })
  const comparison = useQuery({
    queryKey: ['compare', sessionId, d1, d2],
    queryFn: () => fetchComparison(sessionId, d1, d2),
    enabled: !!sessionId && !!d1 && !!d2,
  })

  // Only drivers with stored telemetry; the other driver's pick is disabled
  const driverOptions = (other: string) =>
    (drivers.data ?? [])
      .filter((d) => d.has_telemetry)
      .map((d) => ({
        value: d.code,
        label: d.full_name ? `${d.code} - ${d.full_name}` : d.code,
        disabled: d.code === other,
      }))

  const error = sessions.error ?? drivers.error ?? comparison.error
  const result = comparison.data
  const gap = result?.official_gap_s

  return (
    <main className="min-h-screen bg-slate-950 p-6 text-slate-100">
      <div className="mx-auto max-w-5xl space-y-6">
        <h1 className="text-3xl font-bold">F1 Driver Comparison</h1>

        <div className="grid gap-4 sm:grid-cols-3">
          <Select
            label="Session"
            value={sessionId}
            onChange={(value) => {
              setSessionId(value)
              setD1('') // drivers differ between sessions
              setD2('')
            }}
            options={(sessions.data ?? []).map((s) => ({
              value: s.id,
              label: `${s.year} ${s.race} - ${s.session_type}`,
            }))}
          />
          <Select label="Driver 1" value={d1} onChange={setD1} options={driverOptions(d2)} />
          <Select label="Driver 2" value={d2} onChange={setD2} options={driverOptions(d1)} />
        </div>

        {error && <p className="text-red-400">{error.message}</p>}
        {(sessions.isFetching || drivers.isFetching || comparison.isFetching) && (
          <p className="text-slate-400">Loading...</p>
        )}

        {result && (
          <>
            <div className="grid gap-4 sm:grid-cols-2">
              <DriverCard driver={result.drivers[0]} fallback="#3b82f6" />
              <DriverCard driver={result.drivers[1]} fallback="#f97316" />
            </div>
            {gap != null && (
              <p className="text-lg">
                {gap === 0
                  ? 'Identical lap times'
                  : `${gap > 0 ? d1 : d2} is faster by ${Math.abs(gap).toFixed(3)} s`}
              </p>
            )}
          </>
        )}
      </div>
    </main>
  )
}