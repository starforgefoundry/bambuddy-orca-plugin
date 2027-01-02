import { PluginError, type Call, type Identity, type Listen, type Problem } from '$lib/bridge'

const TICK_MS = 1000

export class SignInManager {
  code = $state<string>()
  problem = $state<Problem>()
  private expiresAt = $state(0)
  private now = $state(0)

  readonly remaining = $derived(Math.max(0, Math.ceil((this.expiresAt - this.now) / TICK_MS)))

  constructor(
    private readonly call: Call,
    listen: Listen,
    private readonly onSignedIn: (identity: Identity) => void,
  ) {
    listen('sign-in-code', ({ user_code, expires_in }) => {
      this.code = user_code
      this.now = Date.now()
      this.expiresAt = this.now + expires_in * TICK_MS
    })
  }

  start = async () => {
    this.code = undefined
    this.problem = undefined
    const clock = setInterval(() => (this.now = Date.now()), TICK_MS)
    try {
      this.onSignedIn(await this.call('signIn', {}))
    } catch (error) {
      this.problem = (error as PluginError).problem
    } finally {
      clearInterval(clock)
    }
  }

  openBrowser = () => this.call('openBrowser', {})
}
