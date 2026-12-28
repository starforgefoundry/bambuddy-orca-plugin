<script lang="ts">
  let { colorHex }: { colorHex: string } = $props()
</script>

<span class="size-3.5 shrink-0 rounded-full border border-foreground/25" style:background={colorHex}></span>
