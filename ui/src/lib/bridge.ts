import type { ErrorCode, PricePreview, PricePreviewRequest, PresetKind, Product } from './orion'
import type { Me, Printer, ProjectFile, PublishResult, Request, Submission, SubmissionResult, Upload } from './orion'

interface OrcaBridge {
  postMessage(data: unknown): void
  close(): void
  onMessage(handler: (data: unknown) => void): void
}

declare global {
  interface Window {
    orca?: OrcaBridge
  }
}

export interface Identity {
  email: string
  name: string
}

export type Boot =
  | { view: 'send'; submissionId: string; projectName: string; identity?: Identity }
  | { view: 'account'; identity?: Identity }

export interface LocalPlate {
  plate_index: number
  name: string
  picture?: string
}

export interface SelectedPreset {
  kind: PresetKind
  name: string
  saved: boolean
}

export interface Selection {
  printer_model?: string
  presets: SelectedPreset[]
}

type LocalErrorCode = 'unavailable' | 'blocked' | 'canceled' | 'failed'

export interface Problem {
  type: ErrorCode | LocalErrorCode
  title: string
  detail?: string
}

/** The calls that the plugin answers, with their arguments and results. */
export interface Calls {
  signIn: (args: object) => Identity
  openBrowser: (args: object) => void
  syncBundle: (args: object) => { products: Product[]; reload_error?: string }
  selection: (args: object) => Selection
  publish: (args: { kind: PresetKind; name: string; product_id?: string; confirm_brim?: boolean }) => PublishResult
  signOut: (args: object) => void
  plates: (args: object) => LocalPlate[]
  me: (args: object) => Me
  printers: (args: object) => { printers: Printer[] }
  requests: (args: { query: string }) => { requests: Request[] }
  upload: (args: object) => Upload
  previewPrice: (args: { request: PricePreviewRequest }) => PricePreview
  exportProject: (args: object) => void
  uploadProject: (args: { request_id: string; printer_model: string }) => ProjectFile
  submit: (args: { submission: Submission }) => SubmissionResult
}

export type Call = <Name extends keyof Calls>(
  name: Name,
  args: Parameters<Calls[Name]>[0],
) => Promise<ReturnType<Calls[Name]>>

export interface Events {
  'upload-progress': { percent: number }
  'sign-in-code': { user_code: string; expires_in: number }
}

export type Listen = <Name extends keyof Events>(name: Name, handler: (event: Events[Name]) => void) => void

export class PluginError extends Error {
  constructor(readonly problem: Problem) {
    super(problem.detail ?? problem.title)
  }
}

const BOOT_ELEMENT_ID = 'orion-boot'
const ORCA_DEFAULTS_STYLE_ID = 'orca-plugin-defaults'

type Message =
  | { type: 'reply'; id: string; result?: unknown; error?: Problem }
  | { [Name in keyof Events]: { type: Name } & Events[Name] }[keyof Events]

export class Bridge {
  private readonly waiting = new Map<string, { resolve: (result: never) => void; reject: (error: Error) => void }>()
  private readonly listeners = new Map<string, (event: never) => void>()

  constructor(private readonly orca: OrcaBridge) {
    orca.onMessage((data) => this.receive(data as Message))
  }

  call: Call = (name, args) =>
    new Promise((resolve, reject) => {
      const id = String(Math.random())
      this.waiting.set(id, { resolve, reject })
      this.orca.postMessage({ id, call: name, args })
    })

  listen: Listen = (name, handler) => {
    this.listeners.set(name, handler as (event: never) => void)
  }

  close = () => this.orca.close()

  private receive(message: Message) {
    if (message.type !== 'reply') {
      this.listeners.get(message.type)?.(message as never)
      return
    }
    const reply = this.waiting.get(message.id)
    this.waiting.delete(message.id)
    if (message.error) reply?.reject(new PluginError(message.error))
    else reply?.resolve(message.result as never)
  }
}

export function readBoot(): Boot {
  return JSON.parse(document.getElementById(BOOT_ELEMENT_ID)!.textContent) as Boot
}

// Orca injects unlayered element styles that beat Tailwind's layered utilities.
export function removeOrcaDefaultStyles(): void {
  const remove = () => document.getElementById(ORCA_DEFAULTS_STYLE_ID)?.remove()
  remove()
  new MutationObserver(remove).observe(document.documentElement, { childList: true, subtree: true })
}
