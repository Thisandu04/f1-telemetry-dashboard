const API_URL = import.meta.env.VITE_API_URL ?? 'http://127.0.0.1:8000'

export interface Session {
  id: string
  year: number
  race: string
  session_type: string
}

export interface Driver {
  code: string
  full_name: string | null
  team: string | null
  team_color: string | null
  has_telemetry: boolean
}

export interface DriverTelemetry {
  code: string
  team: string | null
  team_color: string | null
  lap_time_s: number | null
  channels: {
    speed: (number | null)[]
    throttle: (number | null)[]
    brake: number[]
    gear: number[]
  }
}

export interface Comparison {
  distance_m: number[]
  drivers: DriverTelemetry[]
  time_delta_s: (number | null)[]
  sector_ends_m: number[]
  official_gap_s: number | null
}

async function get<T>(path: string): Promise<T> {
  const response = await fetch(`${API_URL}${path}`)
  if (!response.ok) {
    const body = await response.json().catch(() => null)
    throw new Error(body?.detail ?? `Request failed (${response.status})`)
  }
  return response.json()
}

export const fetchSessions = () => get<Session[]>('/api/sessions')

export const fetchDrivers = (id: string) =>
  get<Driver[]>(`/api/sessions/${id}/drivers`)

export const fetchComparison = (id: string, d1: string, d2: string) =>
  get<Comparison>(`/api/sessions/${id}/compare?d1=${d1}&d2=${d2}`)