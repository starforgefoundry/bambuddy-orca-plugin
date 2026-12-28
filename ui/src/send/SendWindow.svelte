<script lang="ts">
  import type { Boot, Bridge } from '$lib/bridge'
  import { untrack } from 'svelte'
  import SignIn from '../shared/SignIn.svelte'
  import { SendManager } from './send.svelte'
  import SendDialog from './SendDialog.svelte'
  let { boot, bridge }: { boot: Extract<Boot, { view: 'send' }>; bridge: Bridge } = $props()

  const send = untrack(() => new SendManager(boot, bridge.call, bridge.listen))
  void send.open()
  $effect(() => {
    if (send.priceKey) untrack(() => void send.previewPrice())
  })
</script>

{#if send.signedIn}
  <SendDialog {send} oncancel={bridge.close} />
{:else}
  <SignIn signIn={send.signIn} oncancel={bridge.close} />
{/if}
