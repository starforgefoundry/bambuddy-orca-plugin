<script lang="ts">
  import { Button } from '$lib/components/ui/button'
  import * as InputGroup from '$lib/components/ui/input-group'
  import { plateCount } from '$lib/format'
  import { plateStatus, requestStatus } from '$lib/status'
  import Search from '@lucide/svelte/icons/search'
  import X from '@lucide/svelte/icons/x'
  import { Combobox } from 'bits-ui'
  import StatusBadge from '../shared/StatusBadge.svelte'
  import type { SendManager } from './send.svelte'
  let { send }: { send: SendManager } = $props()
  let anchor = $state<HTMLElement | null>(null)
  const copies = $derived(send.sentPlates.reduce((total, plate) => total + plate.copies, 0))
</script>

{#if send.request}
  {@const request = send.request}
  <div class="rounded-md border">
    <div class="flex items-center gap-2 py-2 pr-1.5 pl-3">
      <div class="flex min-w-0 flex-1 items-center justify-between gap-3">
        <div class="min-w-0">
          <p class="truncate text-sm font-semibold">{request.project_name}</p>
          <p class="truncate text-muted-foreground">
            {[request.customer_name, ...(copies ? [plateCount(copies)] : [])].join(' · ')}
          </p>
        </div>
        <StatusBadge status={requestStatus(request)} />
      </div>
      <Button variant="ghost" size="icon-sm" aria-label="Change request" onclick={send.clearRequest}
        ><X /></Button
      >
    </div>
    {#if send.sentPlates.length}
      <ul class="max-h-25 overflow-y-auto border-t px-3 py-1.5" aria-label="Sent plates">
        {#each send.sentPlates as plate (plate.id)}
          <li class="flex h-6 items-center gap-3">
            <span class="min-w-0 flex-1 truncate">{plate.name}</span>
            <span class="w-10 text-muted-foreground">{plate.printer_model}</span>
            <span class="w-8 text-right tabular-nums">× {plate.copies}</span>
            <span class="w-24 text-right text-muted-foreground">{plateStatus(plate)}</span>
          </li>
        {/each}
      </ul>
    {/if}
  </div>
{:else}
  <Combobox.Root
    type="single"
    inputValue={send.search}
    bind:open={send.searching}
    onValueChange={(id) => id && send.choose(id)}
  >
    <InputGroup.Root bind:ref={anchor} class="bg-background">
      <InputGroup.Addon><Search /></InputGroup.Addon>
      <Combobox.Input
        oninput={(event) => send.searchFor(event.currentTarget.value)}
        onfocus={() => (send.searching = true)}
      >
        {#snippet child({ props })}
          <InputGroup.Input {...props} placeholder="Search requests" aria-label="Search requests" />
        {/snippet}
      </Combobox.Input>
    </InputGroup.Root>
    <Combobox.Portal>
      <Combobox.Content
        customAnchor={anchor}
        align="start"
        sideOffset={4}
        class="z-50 max-h-80 w-(--bits-combobox-anchor-width) overflow-y-auto rounded-md border bg-popover p-1 text-[13px] text-popover-foreground shadow-md"
      >
        {#each send.results as request (request.id)}
          <Combobox.Item
            value={request.id}
            label={request.project_name}
            class="flex cursor-pointer items-center justify-between gap-3 rounded-sm px-2 py-1.5 outline-none data-highlighted:bg-accent"
          >
            <span class="min-w-0">
              <span class="block truncate font-medium">{request.project_name}</span>
              <span class="block truncate text-muted-foreground">{request.customer_name}</span>
            </span>
            <StatusBadge status={requestStatus(request)} />
          </Combobox.Item>
        {:else}
          <p class="p-3 text-center text-muted-foreground">No requests</p>
        {/each}
      </Combobox.Content>
    </Combobox.Portal>
  </Combobox.Root>
{/if}
