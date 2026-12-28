import { expect, it } from 'vitest'
import { Bridge } from './bridge'

it('gives each reply to its call, and an error as a problem', async () => {
  const posted: { id: string; call: string }[] = []
  let receive: (data: unknown) => void
  const bridge = new Bridge({
    postMessage: (data) => posted.push(data as never),
    close: () => undefined,
    onMessage: (handler) => (receive = handler),
  })
  const me = bridge.call('me', {})
  const plates = bridge.call('plates', {})
  receive!({ type: 'reply', id: posted[1].id, result: [] })
  receive!({ type: 'reply', id: posted[0].id, error: { type: 'not_staff', title: 'Forbidden' } })
  await expect(plates).resolves.toEqual([])
  await expect(me).rejects.toMatchObject({ problem: { type: 'not_staff' } })
})
