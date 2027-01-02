import type { Filament, Material } from './orion'

const HOSTED_PREFIX = '_local/orionfarm/'
const SECONDS_PER_MINUTE = 60
const MINUTES_PER_HOUR = 60
const MILLIGRAMS_PER_GRAM = 1000
const SMALL_GRAMS = 10

export function formatCents(cents: number): string {
  return `${cents < 0 ? '−' : ''}$${(Math.abs(cents) / 100).toFixed(2)}`
}

export function formatDuration(seconds: number): string {
  const minutes = Math.max(1, Math.round(seconds / SECONDS_PER_MINUTE))
  const hours = Math.floor(minutes / MINUTES_PER_HOUR)
  const rest = minutes % MINUTES_PER_HOUR
  return hours ? `${hours}h ${String(rest).padStart(2, '0')}m` : `${rest}m`
}

export function formatGrams(milligrams: number): string {
  const grams = milligrams / MILLIGRAMS_PER_GRAM
  return `${grams < SMALL_GRAMS ? Number(grams.toFixed(1)) : Math.round(grams)} g`
}

export function plateCount(count: number): string {
  return `${count} ${count === 1 ? 'plate' : 'plates'}`
}

export function materialLabel({ material_type, color_name }: Material): string {
  return `${material_type} · ${color_name}`
}

/** A hosted preset has no match only when the project has a different colour, so the colour tells more than the name. */
export function slicedName({ preset_name, filament_type, color_hex }: Filament): string {
  return preset_name.startsWith(HOSTED_PREFIX) ? `${filament_type} · ${color_hex}` : preset_name
}
