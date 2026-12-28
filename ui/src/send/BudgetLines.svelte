<script lang="ts">
  import { formatCents } from '$lib/format'
  import TriangleAlert from '@lucide/svelte/icons/triangle-alert'
  import type { SendManager } from './send.svelte'
  let { send }: { send: SendManager } = $props()
  const left = $derived(send.budget?.remainder_cents)
</script>

<ul class={['flex flex-col gap-1.5 tabular-nums', send.pricePending && 'opacity-50']} aria-label="Budget">
  {#if left !== undefined}
    <li class="flex justify-between gap-4"><span>Budget left</span>{formatCents(left)}</li>
    <li class="flex justify-between gap-4"><span>Filament cost</span>{formatCents(-send.personalCents)}</li>
    <li
      class={[
        'flex justify-between gap-4 border-t pt-2 text-sm font-semibold',
        send.overBudget && 'text-amber-800 dark:text-amber-300',
      ]}
    >
      <span class="flex items-center gap-1.5"
        >{#if send.overBudget}<TriangleAlert class="size-4" />Over budget{:else}Left after print{/if}</span
      >{formatCents(send.overBudget ? send.personalCents - left : left - send.personalCents)}
    </li>
  {:else}
    <li class="flex justify-between gap-4 text-sm font-semibold">
      <span>Filament cost</span>{formatCents(send.personalCents)}
    </li>
  {/if}
</ul>
