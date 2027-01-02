import { PluginError, type Boot, type Call, type Identity, type Listen, type Problem } from '$lib/bridge'
import type { SelectedPreset } from '$lib/bridge'
import type { Product } from '$lib/orion'
import { SignInManager } from '../shared/sign-in.svelte'

export class PresetManager {
  productId = $state('')
  busy = $state(false)
  published = $state(false)

  constructor(readonly preset: SelectedPreset) {}

  get complete() {
    return this.preset.saved && (this.preset.kind !== 'filament' || !!this.productId)
  }
}

export class AccountManager {
  readonly signIn: SignInManager
  identity = $state.raw<Identity>()
  products = $state.raw<Product[]>([])
  printerModel = $state<string>()
  presets = $state.raw<PresetManager[]>([])
  problem = $state.raw<Problem>()
  /** The preset that waits for the brim confirmation. */
  brimPreset = $state.raw<PresetManager>()

  constructor(
    boot: Extract<Boot, { view: 'account' }>,
    private readonly call: Call,
    listen: Listen,
  ) {
    this.identity = boot.identity
    this.signIn = new SignInManager(call, listen, (identity) => {
      this.identity = identity
      void this.load()
    })
  }

  open = () => (this.identity ? this.load() : this.signIn.start())

  load = async () => {
    await this.refresh()
    await this.attempt(() => this.sync())
  }

  /** The staff member can save or select a preset while this window is open. */
  refresh = async () => {
    const { printer_model, presets } = await this.call('selection', {})
    const before = new Map(this.presets.map((manager) => [JSON.stringify(manager.preset), manager]))
    this.printerModel = printer_model
    this.presets = presets.map((preset) => before.get(JSON.stringify(preset)) ?? new PresetManager(preset))
  }

  publish = async (manager: PresetManager, confirmed = false) => {
    const { kind, name } = manager.preset
    manager.busy = true
    await this.attempt(async () => {
      await this.call('publish', {
        kind,
        name,
        ...(manager.productId ? { product_id: manager.productId } : {}),
        ...(confirmed ? { confirm_brim: true } : {}),
      })
      manager.published = true
      await this.sync()
    })
    manager.busy = false
    if (this.problem?.type === 'brim_on') {
      this.problem = undefined
      this.brimPreset = manager
    }
  }

  confirmBrim = async () => {
    const manager = this.brimPreset!
    this.brimPreset = undefined
    await this.publish(manager, true)
  }

  signOut = () =>
    this.attempt(async () => {
      await this.call('signOut', {})
      this.identity = undefined
      void this.signIn.start()
    })

  private async sync() {
    const { products, reload_error } = await this.call('syncBundle', {})
    this.products = products
    if (reload_error) this.problem = { type: 'failed', title: reload_error }
  }

  private async attempt(work: () => Promise<void>) {
    this.problem = undefined
    try {
      await work()
    } catch (error) {
      this.problem = (error as PluginError).problem
      if (this.problem.type === 'unauthorized') {
        this.identity = undefined
        void this.signIn.start()
      }
    }
  }
}
