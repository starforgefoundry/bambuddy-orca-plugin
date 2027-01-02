import { expect, it } from 'vitest'
import { exact, plate, unmatched } from '../dev/fake-orion'
import { formatCents, formatDuration, formatGrams, slicedName } from './format'

it('formats money, time and grams', () => {
  expect([formatCents(2116), formatCents(-5)]).toEqual(['$21.16', '−$0.05'])
  expect([20, 2760, 11_700, 3570].map(formatDuration)).toEqual(['1m', '46m', '3h 15m', '1h 00m'])
  expect([400, 9_440, 30_100].map(formatGrams)).toEqual(['0.4 g', '9.4 g', '30 g'])
})

it('shows the colour of a hosted preset and the name of a different one', () => {
  const { filaments } = plate(1, 'Base', 1, [exact('blue', 1), unmatched('Generic PLA', '#FFFFFF', 1)])
  expect(filaments.map(slicedName)).toEqual(['PLA · #255AAC', 'Generic PLA'])
})
