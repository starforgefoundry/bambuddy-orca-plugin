<script lang="ts">
  import logo from '../assets/logo.png'
  import { Button } from '$lib/components/ui/button'
  import { Spinner } from '$lib/components/ui/spinner'
  import ExternalLink from '@lucide/svelte/icons/external-link'
  import ProblemAlert from './ProblemAlert.svelte'
  import type { SignInManager } from './sign-in.svelte'
  let { signIn, oncancel }: { signIn: SignInManager; oncancel: () => void } = $props()

  const remaining = $derived(
    `${Math.floor(signIn.remaining / 60)}:${String(signIn.remaining % 60).padStart(2, '0')}`,
  )
</script>

<div class="flex min-h-0 flex-1 flex-col items-center justify-center gap-6 p-8 text-center">
  <img src={logo} alt="Orion" class="h-14" />
  {#if signIn.problem}
    <div class="w-full max-w-sm text-left">
      <ProblemAlert problem={signIn.problem} onretry={signIn.start} />
    </div>
  {:else if signIn.code}
    <div class="flex flex-col gap-2">
      <h2 class="text-sm font-semibold">Type this code in Orion</h2>
      <p class="font-mono text-4xl font-semibold tracking-widest">{signIn.code}</p>
    </div>
    <p class="flex items-center gap-2 text-sm tabular-nums"><Spinner />Wait for approval · {remaining}</p>
    <Button variant="outline" onclick={signIn.openBrowser}><ExternalLink />Open browser</Button>
  {:else}
    <Spinner />
  {/if}
</div>
<footer class="flex shrink-0 justify-end border-t px-5 py-4">
  <Button variant="outline" onclick={oncancel}>Cancel</Button>
</footer>
