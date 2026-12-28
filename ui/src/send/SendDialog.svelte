<script lang="ts">
  import { Button } from '$lib/components/ui/button'
  import { Spinner } from '$lib/components/ui/spinner'
  import * as Tabs from '$lib/components/ui/tabs'
  import ProblemAlert from '../shared/ProblemAlert.svelte'
  import Advanced from './Advanced.svelte'
  import BudgetLines from './BudgetLines.svelte'
  import Options from './Options.svelte'
  import PlateRow from './PlateRow.svelte'
  import PriceLines from './PriceLines.svelte'
  import RequestPicker from './RequestPicker.svelte'
  import type { SendManager } from './send.svelte'
  import TargetSelect from './TargetSelect.svelte'
  import UploadBar from './UploadBar.svelte'
  let { send, oncancel }: { send: SendManager; oncancel: () => void } = $props()

  const retry = $derived(
    send.failure && ['start', 'search', 'price'].includes(send.failure.step) ? send.retry : undefined,
  )
</script>

<div class="min-h-0 flex-1 overflow-y-auto" inert={send.locked}>
  <div class={['flex flex-col gap-5 p-5', send.locked && 'opacity-60']}>
    <section class="flex flex-col gap-3">
      <Tabs.Root bind:value={() => send.owner, send.setOwner}>
        <Tabs.List class="w-full">
          <Tabs.Trigger value="request">Print request</Tabs.Trigger>
          <Tabs.Trigger value="personal">Personal</Tabs.Trigger>
        </Tabs.List>
      </Tabs.Root>
      {#if !send.personal}<RequestPicker {send} />{/if}
    </section>
    <section>
      <div class="flex items-center justify-between gap-3 border-b pb-2.5">
        <h2 class="truncate text-sm font-semibold">{send.fileName}</h2>
        <TargetSelect {send} />
      </div>
      <ul class="divide-y border-b" aria-label="Plates">
        {#each send.plates as plate (plate.index)}
          <PlateRow {plate} selectable={send.plates.length > 1} />
        {/each}
      </ul>
    </section>
    <Advanced {send} />
  </div>
</div>
<footer class="flex shrink-0 flex-col gap-4 border-t px-5 py-4">
  {#if send.failure}<ProblemAlert problem={send.failure.problem} onretry={retry} />{/if}
  <div class="flex items-end justify-between gap-6">
    <div class={['flex flex-col gap-2.5 pb-1.5', send.locked && 'opacity-60']} inert={send.locked}>
      {#if !send.personal}<Options {send} />{/if}
    </div>
    <div class="flex w-72 shrink-0 flex-col gap-4">
      {#if send.uploading}
        <UploadBar percent={send.uploadPercent} />
      {:else if send.personal}
        <BudgetLines {send} />
      {:else if send.bill}
        <PriceLines {send} />
      {/if}
      <div class="flex gap-2">
        <Button variant="outline" disabled={send.sending} onclick={oncancel}>Cancel</Button>
        <Button class="flex-1" disabled={!send.ready} onclick={send.submit}>
          {#if send.sending}<Spinner />{/if}{send.submitLabel}
        </Button>
      </div>
    </div>
  </div>
</footer>
