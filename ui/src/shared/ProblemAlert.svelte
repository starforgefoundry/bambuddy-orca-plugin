<script lang="ts">
  import { Alert, AlertTitle } from '$lib/components/ui/alert'
  import { Button } from '$lib/components/ui/button'
  import type { Problem } from '$lib/bridge'
  import { problemText } from '$lib/problem'
  import TriangleAlert from '@lucide/svelte/icons/triangle-alert'
  import Unplug from '@lucide/svelte/icons/unplug'
  let { problem, onretry }: { problem: Problem; onretry?: () => void } = $props()

  const Icon = $derived(problem.type === 'unavailable' ? Unplug : TriangleAlert)
</script>

<Alert
  variant="destructive"
  class="flex items-center gap-2.5 border-destructive/40 bg-destructive/5 px-3 py-2"
>
  <Icon class="size-4 shrink-0 translate-y-0!" />
  <AlertTitle class="min-w-0 flex-1 wrap-break-word">{problemText(problem)}</AlertTitle>
  {#if onretry}
    <Button size="sm" variant="outline" class="text-foreground" onclick={onretry}>Try again</Button>
  {/if}
</Alert>
