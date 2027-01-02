<script lang="ts">
  let { percent }: { percent: number } = $props()
</script>

<div class="flex items-center gap-3">
  <div class="h-1.5 flex-1 overflow-hidden rounded-full bg-muted">
    <div class="h-full bg-primary" style:width="{percent}%"></div>
  </div>
  <span class="tabular-nums">Upload {percent}%</span>
</div>
