<script lang="ts">
  import { formatDuration } from '$lib/format'
  import TriangleAlert from '@lucide/svelte/icons/triangle-alert'
  import type { PlateManager } from './send.svelte'
  let { plate }: { plate: PlateManager } = $props()
</script>

{#snippet mark(label: string, tone: string)}
  <span class={['inline-flex items-center gap-1 font-medium whitespace-nowrap', tone]}
    ><TriangleAlert class="size-3.5" />{label}</span
  >
{/snippet}
{#if plate.manifest}
  <p class="flex gap-x-3">
    <span class="text-muted-foreground tabular-nums">{formatDuration(plate.manifest.seconds)}</span>
    {#if plate.manifest.brim}{@render mark('Brim on', 'text-amber-800 dark:text-amber-300')}{/if}
  </p>
  {#if !plate.matched}<p>{@render mark('Filament not in Orion', 'text-destructive')}</p>{/if}
{/if}
