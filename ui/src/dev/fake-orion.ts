import { PluginError, type Calls, type LocalPlate, type Problem, type Selection } from '$lib/bridge'
import type { Bill, Filament, Material, Me, PlateManifest, PricePreview, PricePreviewRequest } from '$lib/orion'
import type { Printer, Product, Request, SubmissionResult, Upload } from '$lib/orion'

const SALE_CENTS_PER_KG = 4000
const PURCHASE_CENTS_PER_KG = 2000
const BUILD_PLATE_CENTS = 100
const MILLIGRAMS_PER_KG = 1_000_000

const material = (material_type: string, color_name: string, color_hex: string): Material => ({
  id: `${material_type} ${color_name}`,
  product_id: material_type,
  vendor: 'Bambu Lab',
  material_type,
  color_name,
  color_hex,
  sale_cents_per_kg: SALE_CENTS_PER_KG,
})
export const materials = {
  blue: material('PLA', 'Cobalt', '#255AAC'),
  white: material('PLA', 'White', '#FAFAFA'),
  black: material('PLA', 'Black', '#1F1F23'),
  red: material('PLA', 'Red', '#C43A32'),
  green: material('PETG', 'Green', '#2F8A57'),
}
export type Color = keyof typeof materials

export const exact = (color: Color, grams: number): Omit<Filament, 'filament_index'> => ({
  preset_name: `_local/orionfarm/Bambu Lab ${materials[color].material_type} ${materials[color].color_name} P1S`,
  filament_type: materials[color].material_type,
  color_hex: materials[color].color_hex,
  milligrams: grams * 1000,
  match: 'exact',
  material: materials[color],
  choices: [],
})
export const unmatched = (preset_name: string, color_hex: string, grams: number): Omit<Filament, 'filament_index'> => ({
  preset_name,
  filament_type: 'PLA',
  color_hex,
  milligrams: grams * 1000,
  match: 'none',
  choices: [materials.blue, materials.white, materials.black, materials.red],
})
export const plate = (
  plate_index: number,
  name: string,
  minutes: number,
  filaments: Omit<Filament, 'filament_index'>[],
  brim = false,
): PlateManifest => ({
  plate_index,
  name,
  seconds: minutes * 60,
  milligrams: filaments.reduce((total, { milligrams }) => total + milligrams, 0),
  brim,
  filaments: filaments.map((filament, filament_index) => ({ ...filament, filament_index })),
})
export const request = (project_name: string, customer_name: string, more: Partial<Request> = {}): Request => ({
  id: project_name,
  project_name,
  customer_name,
  status: 'in_queue',
  is_quote: false,
  quote_version: 0,
  payer: 'customer',
  hold_for_payment: true,
  plates: [],
  project_files: [],
  ...more,
})
const printer = (id: string, model: string, colors: Color[]): Printer => ({
  id,
  name: id,
  model,
  slots: colors.map((color, slot) => ({ slot, material: materials[color] })),
})

export const rover = [
  plate(1, 'Base', 195, [exact('blue', 230)]),
  plate(2, 'Gripper', 126, [exact('blue', 130)]),
  plate(3, 'Joint covers', 46, [exact('black', 60)], true),
]

/** The plugin with an Orion behind it, for the tests and the dev server. A call can have a list of problems first. */
export class FakeOrion implements Calls {
  calls: { name: keyof Calls; args: unknown }[] = []
  problems: Partial<Record<keyof Calls, Problem['type'][]>> = {}
  pictures: Record<number, string> = {}
  manifests = rover
  openRequests: Request[] = [request('Rover arm', 'Priya Nolan')]
  budget: Me['budget'] = { limit_cents: 2000, used_cents: 850, reserved_cents: 120, remainder_cents: 1030 }
  existing: Partial<Record<string, { milligrams: number; member?: boolean; fee?: number }>> = {}
  chosen: Selection = { printer_model: 'P1S', presets: [] }
  reloadError?: string
  products: Product[] = [
    { id: 'PLA', vendor: 'Bambu Lab', material_type: 'PLA', filament_type: 'PLA' },
    { id: 'PETG', vendor: 'Bambu Lab', material_type: 'PETG', filament_type: 'PETG' },
  ]

  answer = async <Name extends keyof Calls>(name: Name, args: Parameters<Calls[Name]>[0]) => {
    this.calls.push({ name, args: structuredClone(args) })
    const type = this.problems[name]?.shift()
    if (type) throw new PluginError({ type, title: type })
    return structuredClone(await (this[name] as (args: unknown) => ReturnType<Calls[Name]>)(args))
  }

  of = (name: keyof Calls) => this.calls.filter((call) => call.name === name).map(({ args }) => args)

  signIn = () => ({ email: 'staff@example.org', name: 'Test Staff' })
  openBrowser = () => undefined
  signOut = () => undefined
  exportProject = () => undefined
  syncBundle = () => ({ products: this.products, reload_error: this.reloadError })
  selection = () => this.chosen
  publish = ({ name }: { name: string }) => ({ names: [name] })
  plates = (): LocalPlate[] =>
    this.manifests.map(({ plate_index, name }) => ({ plate_index, name, picture: this.pictures[plate_index] }))
  me = (): Me => ({ email: 'staff@example.org', name: 'Test Staff', budget: this.budget })
  printers = () => ({
    printers: [
      printer('P1S A', 'P1S', ['blue', 'black', 'white', 'red']),
      printer('P1S B', 'P1S', ['white', 'green']),
      printer('P1S C', 'P1S', ['blue', 'black']),
      printer('H2S A', 'H2S', ['black']),
    ],
  })
  requests = ({ query }: { query: string }) => ({
    requests: this.openRequests.filter(({ project_name, customer_name }) =>
      `${project_name} ${customer_name}`.toLowerCase().includes(query.trim().toLowerCase()),
    ),
  })
  upload = (): Upload => ({
    upload_id: 'upload-1',
    sha256: '',
    size_bytes: 1,
    printer_model: 'P1S',
    nozzle: '0.4',
    plates: this.manifests,
  })
  uploadProject = ({ request_id, printer_model }: { request_id: string; printer_model: string }) => ({
    id: 'file-1',
    request_id,
    printer_model,
    name: 'Rover arm P1S',
    version: 1,
    uploaded_at: '2027-01-04T11:00:00Z',
  })
  previewPrice = ({ request }: { request: PricePreviewRequest }): PricePreview => {
    const milligrams = request.plates.reduce(
      (total, { plate_index, copies }) =>
        total + copies * this.manifests.find((manifest) => manifest.plate_index === plate_index)!.milligrams,
      0,
    )
    const owner = this.openRequests.find(({ id }) => id === request.request_id)
    if (!owner) {
      const cost_cents = Math.round((milligrams * PURCHASE_CENTS_PER_KG) / MILLIGRAMS_PER_KG)
      const over_budget = cost_cents > (this.budget.remainder_cents ?? Infinity)
      return { priced: true, personal: { cost_cents, over_budget, budget: this.budget } }
    }
    const before = this.bill(owner, 0, 0)
    const copies = request.plates.reduce((total, plate) => total + plate.copies, 0)
    const bill = this.bill(owner, milligrams, copies)
    const priced = owner.payment_status !== 'paid'
    return {
      quote_version: owner.quote_version,
      priced,
      send_cents: priced ? bill.total_cents - before.total_cents : 0,
      bill: priced ? bill : before,
    }
  }
  submit = (): SubmissionResult => ({ plates: [] })

  private bill(owner: Request, addedMilligrams: number, addedCopies: number): Bill {
    const { milligrams = 0, member, fee = 0 } = this.existing[owner.id] ?? {}
    const plates = owner.plates.filter(({ status }) => status !== 'canceled')
    const copies = addedCopies + plates.reduce((total, plate) => total + plate.copies, 0)
    const total = milligrams + addedMilligrams
    const lines: Bill['lines'] = [
      {
        name: '3D Print Material',
        description: `PLA, ${Math.round(total / 1000)} g`,
        quantity: 1,
        unit_cents: Math.round((total * SALE_CENTS_PER_KG) / MILLIGRAMS_PER_KG),
      },
    ]
    if (copies > 1) lines.push({ name: 'Additional Build Plate', quantity: copies - 1, unit_cents: BUILD_PLATE_CENTS })
    const subtotal_cents = lines.reduce((sum, line) => sum + line.quantity * line.unit_cents, 0)
    const discount = member ? Math.round(subtotal_cents / 10) : 0
    return {
      lines,
      discounts: discount ? [{ name: 'Member Discount (10%)', cents: discount }] : [],
      additional_fee_cents: fee,
      subtotal_cents,
      total_cents: subtotal_cents - discount + fee,
    }
  }
}
