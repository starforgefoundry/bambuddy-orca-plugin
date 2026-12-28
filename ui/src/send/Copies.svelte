<script lang="ts">
  import { Button } from '$lib/components/ui/button'
  import * as ButtonGroup from '$lib/components/ui/button-group'
  import Minus from '@lucide/svelte/icons/minus'
  import Plus from '@lucide/svelte/icons/plus'
  import type { PlateManager } from './send.svelte'
  let { plate }: { plate: PlateManager } = $props()
  const MAX_COPIES = 99
</script>

<ButtonGroup.Root>
  <Button
    variant="outline"
    size="icon-sm"
    aria-label="Fewer copies of {plate.name}"
    disabled={!plate.selected || plate.copies <= 1}
    onclick={() => plate.copies--}><Minus /></Button
  >
  <ButtonGroup.Text
    class={['min-w-9 justify-center bg-transparent px-1 tabular-nums', !plate.selected && 'opacity-50']}
    >{plate.copies}</ButtonGroup.Text
  >
  <Button
    variant="outline"
    size="icon-sm"
    aria-label="More copies of {plate.name}"
    disabled={!plate.selected || plate.copies >= MAX_COPIES}
    onclick={() => plate.copies++}><Plus /></Button
  >
</ButtonGroup.Root>
