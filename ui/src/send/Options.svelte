<script lang="ts">
  import { Checkbox } from '$lib/components/ui/checkbox'
  import Lock from '@lucide/svelte/icons/lock-keyhole'
  import type { SendManager } from './send.svelte'
  let { send }: { send: SendManager } = $props()
</script>

{#if send.quoteOpen}
  <p class="flex items-center gap-2"><Lock class="size-4" />Held until quote approval</p>
  <label class="flex cursor-pointer items-center gap-2"
    ><Checkbox bind:checked={send.sendQuote} />Send quote to customer</label
  >
{:else if send.canHold}
  <label class="flex cursor-pointer items-center gap-2"
    ><Checkbox bind:checked={send.holdForPayment} />Hold for payment</label
  >
{/if}
<label class="flex cursor-pointer items-center gap-2"
  ><Checkbox bind:checked={send.uploadProject} />Upload project file</label
>
