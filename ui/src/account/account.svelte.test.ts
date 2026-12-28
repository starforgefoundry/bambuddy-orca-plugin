import { beforeEach, expect, it } from 'vitest'
import { FakeOrion } from '../dev/fake-orion'
import { AccountManager } from './account.svelte'

let orion: FakeOrion
let account: AccountManager

async function open(signedIn = true) {
  const identity = signedIn ? { email: 'staff@example.org', name: 'Test Staff' } : undefined
  account = new AccountManager({ view: 'account', identity }, orion.answer, () => undefined)
  await account.open()
  await new Promise((resolve) => setTimeout(resolve))
}

beforeEach(() => {
  orion = new FakeOrion()
  orion.chosen.presets = [
    { kind: 'machine', name: 'Farm P1S 0.4', saved: false },
    { kind: 'process', name: 'Draft', saved: true },
    { kind: 'filament', name: 'Tuned PLA', saved: true },
  ]
})

it('publishes a saved preset, and a filament only with a product', async () => {
  await open()
  const [machine, process, filament] = account.presets
  expect([machine, process, filament].map(({ complete }) => complete)).toEqual([false, true, false])
  filament.productId = 'PLA'
  await account.publish(filament)
  expect(orion.of('publish')).toEqual([{ kind: 'filament', name: 'Tuned PLA', product_id: 'PLA' }])
  expect(filament.published).toBe(true)
  expect(orion.of('syncBundle')).toHaveLength(2)
})

it('asks before it publishes a process with a brim', async () => {
  orion.problems.publish = ['brim_on']
  await open()
  const process = account.presets[1]
  await account.publish(process)
  expect([account.brimPreset, account.problem, process.published]).toEqual([process, undefined, false])
  await account.confirmBrim()
  expect(orion.of('publish')).toEqual([
    { kind: 'process', name: 'Draft' },
    { kind: 'process', name: 'Draft', confirm_brim: true },
  ])
  expect(process.published).toBe(true)
})

it('keeps the state of a preset that did not change, and shows a new one', async () => {
  await open()
  await account.publish(account.presets[1])
  orion.chosen.presets = [...orion.chosen.presets.slice(0, 2), { kind: 'filament', name: 'Soft', saved: true }]
  await account.refresh()
  expect(account.presets.map(({ preset, published }) => [preset.name, published])).toEqual([
    ['Farm P1S 0.4', false],
    ['Draft', true],
    ['Soft', false],
  ])
})

it('shows why OrcaSlicer refused the new presets', async () => {
  orion.reloadError = 'Draft has unsaved changes'
  await open()
  expect(account.problem?.title).toBe('Draft has unsaved changes')
  expect(account.products).toHaveLength(2)
})

it('starts the sign-in when signed out, and after a sign-out', async () => {
  await open(false)
  expect(account.identity?.name).toBe('Test Staff')
  await account.signOut()
  expect(orion.of('signIn')).toHaveLength(2)
})

it('stays signed in when Orion does not answer the sign-out', async () => {
  orion.problems.signOut = ['unavailable']
  await open()
  await account.signOut()
  expect([account.identity?.name, account.problem?.type]).toEqual(['Test Staff', 'unavailable'])
})
