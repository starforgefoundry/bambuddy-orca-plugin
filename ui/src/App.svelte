<script lang="ts">
  import type { Boot, Bridge } from '$lib/bridge'
  import AccountWindow from './account/AccountWindow.svelte'
  import SendWindow from './send/SendWindow.svelte'
  let { boot, bridge }: { boot: Boot; bridge: Bridge } = $props()
</script>

<main class="flex h-dvh flex-col overflow-hidden bg-background text-[13px] text-foreground">
  {#if boot.view === 'send'}
    <SendWindow {boot} {bridge} />
  {:else}
    <AccountWindow {boot} {bridge} />
  {/if}
</main>
