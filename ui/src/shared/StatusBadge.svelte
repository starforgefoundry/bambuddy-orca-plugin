<script lang="ts">
  import { Badge } from '$lib/components/ui/badge'
  import type { Status, Tone } from '$lib/status'
  let { status }: { status: Status } = $props()

  const TONES: Record<Tone, string> = {
    neutral: 'bg-muted text-foreground/75',
    info: 'bg-info/15 text-sky-800 dark:text-sky-300',
    success: 'bg-success/15 text-emerald-800 dark:text-emerald-300',
    warning: 'bg-warning/15 text-amber-800 dark:text-amber-300',
    danger: 'bg-destructive/15 text-red-700 dark:text-red-300',
  }
</script>

<Badge variant="secondary" class={TONES[status.tone]}><status.icon />{status.label}</Badge>
