<script lang="ts">
  import * as Collapsible from '$lib/components/ui/collapsible'
  import { Switch } from '$lib/components/ui/switch'
  import ChevronRight from '@lucide/svelte/icons/chevron-right'
  import { PRINT_OPTIONS, type SendManager } from './send.svelte'
  let { send }: { send: SendManager } = $props()
  let content = $state<HTMLElement | null>(null)
</script>

<Collapsible.Root onOpenChangeComplete={(open) => open && content?.scrollIntoView({ block: 'end' })}>
  <Collapsible.Trigger
    class="group flex cursor-pointer items-center gap-1.5 rounded-sm text-sm font-semibold outline-none focus-visible:ring-2 focus-visible:ring-ring"
  >
    <ChevronRight class="size-4 transition-transform group-data-[state=open]:rotate-90" />Advanced
  </Collapsible.Trigger>
  <Collapsible.Content bind:ref={content} class="scroll-mb-5">
    <div class="grid grid-cols-2 gap-x-10 gap-y-3 pt-3 pl-5.5">
      {#each PRINT_OPTIONS as { id, label } (id)}
        <label class="flex cursor-pointer items-center justify-between gap-3"
          >{label}<Switch bind:checked={send.options[id]} /></label
        >
      {/each}
    </div>
  </Collapsible.Content>
</Collapsible.Root>
