<script lang="ts">
  import * as Select from '$lib/components/ui/select'
  import Printer from '@lucide/svelte/icons/printer-3d'
  import Swatch from '../shared/Swatch.svelte'
  import { ANY_PRINTER, type SendManager } from './send.svelte'
  let { send }: { send: SendManager } = $props()
  const anyLabel = $derived(`Any ${send.model ?? 'printer'}`)
  const label = $derived(send.printers.find(({ id }) => id === send.target)?.name ?? anyLabel)
</script>

<Select.Root type="single" bind:value={send.target} disabled={!send.printers.length}>
  <Select.Trigger aria-label="Printer" size="sm" class="bg-background text-[13px] dark:bg-background">
    <span class="flex items-center gap-1.5"><Printer />{label}</span>
  </Select.Trigger>
  <Select.Content align="end" class="min-w-56">
    <Select.Item value={ANY_PRINTER} label={anyLabel} />
    <Select.Separator />
    {#each send.printers as printer (printer.id)}
      <Select.Item value={printer.id} label={printer.name}>
        <span class="flex flex-1 items-center justify-between gap-6"
          >{printer.name}<span class="flex gap-1"
            >{#each printer.slots as { slot, material } (slot)}{#if material}<Swatch
                  colorHex={material.color_hex}
                />{/if}{/each}</span
          ></span
        >
      </Select.Item>
    {/each}
  </Select.Content>
</Select.Root>
