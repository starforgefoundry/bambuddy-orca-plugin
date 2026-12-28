<script lang="ts">
  import { formatCents } from '$lib/format'
  import type { SendManager } from './send.svelte'
  let { send }: { send: SendManager } = $props()
</script>

<ul class={['flex flex-col gap-1.5 tabular-nums', send.pricePending && 'opacity-50']} aria-label="Price">
  {#each send.lines as line, i (i)}
    <li class="flex justify-between gap-4">
      <span class="min-w-0"
        >{line.name}{#if line.detail}{' '}<span class="ml-1 text-muted-foreground">{line.detail}</span
          >{/if}</span
      >{line.amount}
    </li>
  {/each}
  <li class={['flex justify-between gap-4 text-sm font-semibold', send.lines.length && 'border-t pt-2']}>
    <span>Total</span>{send.free ? 'No price' : formatCents(send.bill!.total_cents)}
  </li>
  {#if send.sendCents !== undefined}
    <li class="flex justify-between gap-4 text-muted-foreground">
      <span>This send</span>{formatCents(send.sendCents)}
    </li>
  {/if}
</ul>
