import type { Boot, Problem } from '$lib/bridge'
import { exact, FakeOrion, plate, request, rover, unmatched } from './fake-orion'

const pictureFiles = import.meta.glob<string>('./pictures/*.png', { eager: true, query: '?url', import: 'default' })
const NEVER = new Promise<never>(() => undefined)
const PICTURES: Record<string, string> = {
  Base: 'Chassis',
  Gripper: 'Steering arms',
  'Joint covers': 'Caps',
  Hub: 'Guide',
  Clips: 'Rail clips',
  'Card box': 'Drawer',
  'Door sign': 'Door sign',
  'Game tokens': 'Game tokens',
  'Side box': 'Drawer',
  Divider: 'Pen tray',
  'Riser, left': 'Drawer',
  'Riser, right': 'Pen tray',
  Wheels: 'Wheel hubs',
  Deck: 'Upper deck',
  'Sensor bracket': 'Sensor mounts',
  'Motor housing': 'Drive housing',
  'Rail clips': 'Rail clips',
}

const kite = [plate(1, 'Hub', 84, [exact('white', 110)]), plate(2, 'Clips', 52, [exact('black', 75)])]
const riser = (left: string, right: string) => [
  plate(1, left, 72, [exact('green', 135)]),
  plate(2, right, 75, [exact('green', 145)]),
]
const sent = { name: 'Arm left', printer_model: 'H2S', copies: 2, status: 'printing' } as const

interface State {
  file?: string
  setup?: (orion: FakeOrion) => void
  boot?: Partial<Boot>
  progress?: number
}

function fails(...problems: [keyof FakeOrion['problems'], ...Problem['type'][]][]) {
  return (orion: FakeOrion) => problems.forEach(([call, ...types]) => (orion.problems[call] = types))
}

const signedOut: State = {
  boot: { identity: undefined },
  setup: (orion) => (orion.signIn = () => NEVER as never),
}
const publish = (orion: FakeOrion) => {
  orion.chosen.presets = [
    { kind: 'machine', name: 'Farm P1S 0.4', saved: false },
    { kind: 'process', name: '0.20mm Draft', saved: true },
    { kind: 'filament', name: 'Tuned PLA', saved: true },
    { kind: 'filament', name: 'Generic PETG', saved: false },
  ]
}

/** Open a state with `?state=<name>&theme=dark`. */
export const STATES: Record<string, State> = {
  request: {},
  filaments: {
    file: 'Game night set',
    setup: (orion) => {
      orion.openRequests = [request('Game night set', 'Wren Doyle')]
      orion.manifests = [
        plate(1, 'Card box', 72, [exact('green', 135)]),
        plate(2, 'Door sign', 108, [exact('white', 84), exact('blue', 22)]),
        plate(3, 'Game tokens', 155, [exact('white', 31), exact('blue', 28), exact('red', 30), exact('black', 34)]),
      ]
    },
  },
  'no-match': {
    setup: (orion) => {
      orion.manifests = [
        plate(1, 'Base', 195, [exact('black', 218), unmatched('_local/orionfarm/Bambu Lab PLA Cobalt P1S', '#2E6FD8', 12)]),
        plate(2, 'Gripper', 126, [unmatched('Generic PLA', '#255AAC', 130)]),
        rover[2],
      ]
    },
  },
  quote: {
    file: 'Kite connectors',
    setup: (orion) => {
      orion.openRequests = [request('Kite connectors', 'Omar Blake', { is_quote: true })]
      orion.manifests = kite
    },
  },
  budget: {
    file: 'Monitor riser',
    setup: (orion) => {
      orion.manifests = riser('Riser, left', 'Riser, right')
      orion.budget = { limit_cents: 2000, used_cents: 1760, reserved_cents: 0, remainder_cents: 240 }
    },
  },
  'budget-left': { file: 'Monitor riser', setup: (orion) => (orion.manifests = riser('Riser, left', 'Riser, right')) },
  price: {
    file: 'Desk organizer',
    setup: (orion) => {
      const plates = [{ ...sent, id: '1', name: 'Tray', status: 'done' as const }]
      orion.openRequests = [request('Desk organizer', 'Lena Hart', { payment_status: 'pending', quote_version: 1, plates })]
      orion.existing = { 'Desk organizer': { milligrams: 280_000, member: true, fee: 250 } }
      orion.manifests = riser('Side box', 'Divider')
    },
  },
  sends: {
    setup: (orion) => {
      const plates = [
        { ...sent, id: '1' },
        { ...sent, id: '2', name: 'Arm right', status: 'held' as const, hold: 'payment' as const },
        { ...sent, id: '3', name: 'Shoulder', copies: 1, status: 'done' as const },
        { ...sent, id: '4', name: 'Wrist', copies: 1, status: 'check' as const },
        { ...sent, id: '5', name: 'Wheels', printer_model: 'P1S', copies: 4, status: 'queued' as const },
      ]
      orion.openRequests = [request('Rover arm', 'Priya Nolan', { plates })]
      orion.existing = { 'Rover arm': { milligrams: 640_000 } }
    },
  },
  search: {
    setup: (orion) => {
      orion.openRequests = [
        request('Rover arm', 'Priya Nolan'),
        request('Rowing seat mounts', 'Ida Marsh', { payer: 'organization', organization_name: 'Robotics Club' }),
        request('Camera rail', 'Rosa Lin', { payment_status: 'paid' }),
      ]
    },
  },
  paid: {
    file: 'Camera rail',
    setup: (orion) => {
      const plates = [{ ...sent, id: '1', name: 'Rail', copies: 1, status: 'done' as const }]
      orion.openRequests = [request('Camera rail', 'Asha Lin', { payment_status: 'paid', plates })]
      orion.manifests = [plate(1, 'Rail clips', 52, [exact('black', 205)])]
    },
  },
  organization: {
    file: 'Seat mounts',
    setup: (orion) => {
      orion.openRequests = [
        request('Rowing seat mounts', 'Ida Marsh', { payer: 'organization', organization_name: 'Robotics Club' }),
      ]
      orion.manifests = kite
    },
  },
  many: {
    setup: (orion) => {
      orion.manifests = [
        ...rover,
        plate(4, 'Wheels', 130, [exact('blue', 150)]),
        plate(5, 'Deck', 95, [exact('blue', 115)]),
        plate(6, 'Sensor bracket', 48, [exact('blue', 55)]),
        plate(7, 'Motor housing', 233, [exact('blue', 260)]),
      ]
    },
  },
  'no-picture': { setup: (orion) => (orion.plates = () => rover) },
  uploading: { progress: 62, setup: (orion) => (orion.upload = () => NEVER as never) },
  error: { setup: fails(['submit', 'unavailable']) },
  'error-start': { setup: fails(['upload', 'unavailable'], ['printers', 'unavailable'], ['requests', 'unavailable']) },
  'farm-off': { setup: fails(['upload', 'farm_off']) },
  'price-changed': { setup: fails(['submit', 'quote_version_changed']) },
  'sign-in': signedOut,
  'sign-in-denied': { boot: { identity: undefined }, setup: fails(['signIn', 'access_denied']) },
  account: { boot: { view: 'account' }, setup: publish },
  brim: {
    boot: { view: 'account' },
    setup: (orion) => {
      publish(orion)
      orion.problems.publish = ['brim_on']
    },
  },
}

const parameters = new URLSearchParams(location.search)
const state = STATES[parameters.get('state') ?? 'request']
const theme = parameters.get('theme') ?? 'light'
const COLOURS = {
  light: { '--orca-bg': '#ffffff', '--orca-fg': '#363636', '--orca-accent': '#009688' },
  dark: { '--orca-bg': '#2b2b2b', '--orca-fg': '#fafafa', '--orca-accent': '#00675b' },
}

const orion = new FakeOrion()
state.setup?.(orion)
orion.pictures = Object.fromEntries(
  orion.manifests.map(({ plate_index, name }) => [plate_index, pictureFiles[`./pictures/${PICTURES[name]}.png`]]),
)

document.documentElement.dataset.orcaTheme = theme
for (const [name, value] of Object.entries(COLOURS[theme as keyof typeof COLOURS])) {
  document.documentElement.style.setProperty(name, value)
}
document.getElementById('orion-boot')!.textContent = JSON.stringify({
  view: 'send',
  submissionId: 'submission-1',
  projectName: state.file ?? 'Rover arm',
  identity: { email: 'staff@example.org', name: 'Test Staff' },
  ...state.boot,
})

let receive: (data: unknown) => void
window.orca = {
  onMessage: (handler) => (receive = handler),
  close: () => undefined,
  async postMessage(data) {
    const { id, call, args } = data as { id: string; call: 'me'; args: object }
    if ((call as string) === 'signIn') receive({ type: 'sign-in-code', user_code: 'WDJB-MJHT', expires_in: 581 })
    if ((call as string) === 'upload') receive({ type: 'upload-progress', percent: state.progress ?? 100 })
    try {
      receive({ type: 'reply', id, result: await orion.answer(call, args) })
    } catch (error) {
      receive({ type: 'reply', id, error: (error as { problem: Problem }).problem })
    }
  },
}
