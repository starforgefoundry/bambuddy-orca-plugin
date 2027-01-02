<script lang="ts">
  import * as Select from '$lib/components/ui/select'
  import { formatGrams, materialLabel, slicedName } from '$lib/format'
  import type { Filament } from '$lib/orion'
  import Swatch from '../shared/Swatch.svelte'
  import type { PlateManager } from './send.svelte'
  let { plate, filament }: { plate: PlateManager; filament: Filament } = $props()
  const material = $derived(plate.material(filament))
</script>

<li class="flex h-6 items-center gap-2">
  <Swatch colorHex={material?.color_hex ?? filament.color_hex} />
  {#if filament.match === 'exact'}
    <span class="min-w-0 flex-1 truncate" title={materialLabel(filament.material!)}
      >{materialLabel(filament.material!)}</span
    >
  {:else}
    <Select.Root
      type="single"
      disabled={!filament.choices.length}
      bind:value={() => material?.id ?? '', (id) => plate.choose(filament, id)}
    >
      <Select.Trigger
        size="sm"
        aria-label="Filament for {slicedName(filament)}"
        aria-invalid={!material}
        class="h-6! min-w-0 flex-1 gap-1 bg-background px-1.5 py-0 text-[13px] shadow-none aria-invalid:ring-0 data-placeholder:font-medium data-placeholder:text-destructive dark:bg-background"
      >
        <span class="truncate">{material ? materialLabel(material) : slicedName(filament)}</span>
      </Select.Trigger>
      <Select.Content align="start">
        {#each filament.choices as choice (choice.id)}
          <Select.Item value={choice.id} label={materialLabel(choice)}>
            <Swatch colorHex={choice.color_hex} />{materialLabel(choice)}
            <span class="text-muted-foreground">{choice.vendor}</span>
          </Select.Item>
        {/each}
      </Select.Content>
    </Select.Root>
  {/if}
  <span class="w-10 text-right text-muted-foreground tabular-nums">{formatGrams(filament.milligrams)}</span>
</li>
