<script lang="ts">
  import { Checkbox } from '$lib/components/ui/checkbox'
  import Copies from './Copies.svelte'
  import PlateFilament from './PlateFilament.svelte'
  import PlateMarks from './PlateMarks.svelte'
  import type { PlateManager } from './send.svelte'
  let { plate, selectable }: { plate: PlateManager; selectable: boolean } = $props()
</script>

<li class="flex items-center gap-4 py-3">
  {#if selectable}
    <Checkbox aria-label="Send {plate.name}" bind:checked={plate.selected} />
  {/if}
  <div class={['flex min-w-0 flex-1 items-center gap-3', !plate.selected && 'opacity-50']}>
    {#if plate.picture}
      <img src={plate.picture} alt="" class="size-16 shrink-0 object-contain" />
    {:else}
      <span
        class="flex size-16 shrink-0 items-center justify-center rounded-md bg-muted text-lg font-semibold text-muted-foreground"
        >{plate.index}</span
      >
    {/if}
    <div class="min-w-0 flex-1">
      <p class="truncate text-sm font-semibold">{plate.name}</p>
      <PlateMarks {plate} />
    </div>
    <ul class="flex w-50 shrink-0 flex-col gap-0.5" aria-label="Filament">
      {#each plate.manifest?.filaments as filament (filament.filament_index)}
        <PlateFilament {plate} {filament} />
      {/each}
    </ul>
  </div>
  <Copies {plate} />
</li>
