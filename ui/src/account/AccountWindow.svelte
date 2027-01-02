<script lang="ts">
  import type { Boot, Bridge } from '$lib/bridge'
  import * as AlertDialog from '$lib/components/ui/alert-dialog'
  import { Button } from '$lib/components/ui/button'
  import { untrack } from 'svelte'
  import logo from '../assets/logo.png'
  import ProblemAlert from '../shared/ProblemAlert.svelte'
  import SignIn from '../shared/SignIn.svelte'
  import { AccountManager } from './account.svelte'
  import PresetRow from './PresetRow.svelte'
  let { boot, bridge }: { boot: Extract<Boot, { view: 'account' }>; bridge: Bridge } = $props()

  const account = untrack(() => new AccountManager(boot, bridge.call, bridge.listen))
  void account.open()
</script>

<svelte:window onfocus={() => account.identity && account.refresh()} />

{#if account.identity}
  <div class="min-h-0 flex-1 overflow-y-auto">
    <div class="flex flex-col gap-6 p-5">
      <header class="flex items-center gap-4">
        <img src={logo} alt="Orion" class="h-9" />
        <div class="min-w-0 flex-1 text-right">
          <p class="truncate text-sm font-semibold">{account.identity.name}</p>
          <p class="truncate text-muted-foreground">{account.identity.email}</p>
        </div>
      </header>
      <section>
        <div class="flex items-center justify-between gap-3 border-b pb-2.5">
          <h2 class="text-sm font-semibold">Publish presets</h2>
          <span class="text-muted-foreground">{account.printerModel ?? 'No farm printer selected'}</span>
        </div>
        <ul class="divide-y border-b">
          {#each account.presets as manager (manager)}
            <PresetRow {account} {manager} />
          {/each}
        </ul>
      </section>
    </div>
  </div>
  <footer class="flex shrink-0 flex-col gap-4 border-t px-5 py-4">
    {#if account.problem}<ProblemAlert problem={account.problem} />{/if}
    <div class="flex justify-between">
      <Button variant="outline" onclick={account.signOut}>Sign out</Button>
      <Button variant="outline" onclick={bridge.close}>Close</Button>
    </div>
  </footer>
  <AlertDialog.Root bind:open={() => !!account.brimPreset, () => (account.brimPreset = undefined)}>
    <AlertDialog.Content>
      <AlertDialog.Header>
        <AlertDialog.Title>Publish with the brim on?</AlertDialog.Title>
        <AlertDialog.Description>{account.brimPreset?.preset.name}</AlertDialog.Description>
      </AlertDialog.Header>
      <AlertDialog.Footer>
        <AlertDialog.Cancel>Cancel</AlertDialog.Cancel>
        <AlertDialog.Action onclick={account.confirmBrim}>Publish</AlertDialog.Action>
      </AlertDialog.Footer>
    </AlertDialog.Content>
  </AlertDialog.Root>
{:else}
  <SignIn signIn={account.signIn} oncancel={bridge.close} />
{/if}
