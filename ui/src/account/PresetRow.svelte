<script lang="ts">
  import { Button } from '$lib/components/ui/button'
  import * as Select from '$lib/components/ui/select'
  import { Spinner } from '$lib/components/ui/spinner'
  import type { PresetKind, Product } from '$lib/orion'
  import Check from '@lucide/svelte/icons/check'
  import type { AccountManager, PresetManager } from './account.svelte'
  let { account, manager }: { account: AccountManager; manager: PresetManager } = $props()

  const KINDS: Record<PresetKind, string> = { machine: 'Printer', process: 'Process', filament: 'Filament' }
  const productLabel = ({ vendor, material_type }: Product) => `${vendor} ${material_type}`
  const product = $derived(account.products.find(({ id }) => id === manager.productId))
</script>

<li class="flex min-h-16 items-center gap-3 py-2.5">
  <span class="w-15 shrink-0 text-muted-foreground">{KINDS[manager.preset.kind]}</span>
  <div class="flex min-w-0 flex-1 flex-col gap-1.5">
    <span class={['truncate font-medium', !manager.preset.saved && 'opacity-60']}>{manager.preset.name}</span>
    {#if manager.preset.kind === 'filament' && manager.preset.saved}
      <Select.Root type="single" bind:value={manager.productId}>
        <Select.Trigger
          size="sm"
          aria-label="Product for {manager.preset.name}"
          class="w-full bg-background text-[13px] dark:bg-background"
        >
          <span class="truncate">{product ? productLabel(product) : 'Select product'}</span>
        </Select.Trigger>
        <Select.Content>
          {#each account.products as choice (choice.id)}
            <Select.Item value={choice.id} label={productLabel(choice)} />
          {/each}
        </Select.Content>
      </Select.Root>
    {/if}
  </div>
  <Button
    variant="outline"
    size="sm"
    class="w-26 shrink-0"
    disabled={!manager.complete || !account.printerModel || manager.busy}
    onclick={() => account.publish(manager)}
  >
    {#if manager.busy}<Spinner />{:else if manager.published}<Check />{/if}
    {manager.preset.saved ? (manager.published ? 'Published' : 'Publish') : 'Not saved'}
  </Button>
</li>
