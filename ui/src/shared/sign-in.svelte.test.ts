import { expect, it } from 'vitest'
import type { Events, Identity } from '$lib/bridge'
import { FakeOrion } from '../dev/fake-orion'
import { SignInManager } from './sign-in.svelte'

it('shows the code while it waits, and starts again after a refusal', async () => {
  const orion = new FakeOrion()
  orion.problems.signIn = ['access_denied']
  let show: (event: Events['sign-in-code']) => void
  const signedIn: Identity[] = []
  const signIn = new SignInManager(
    orion.answer,
    (_, handler) => (show = handler as typeof show),
    (identity) => signedIn.push(identity),
  )
  const waiting = signIn.start()
  show!({ user_code: 'WDJB-MJHT', expires_in: 600 })
  expect([signIn.code, signIn.remaining]).toEqual(['WDJB-MJHT', 600])
  await waiting
  expect(signIn.problem?.type).toBe('access_denied')
  await signIn.start()
  expect([signIn.code, signIn.problem, signedIn.length]).toEqual([undefined, undefined, 1])
})
