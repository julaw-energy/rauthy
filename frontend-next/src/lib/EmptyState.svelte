<script lang="ts">
    import type { Component } from 'svelte';

    // What a list says while it has nothing to show.
    let { icon: Icon, text }: { icon: Component<{ class?: string }>; text: string } = $props();
</script>

<div class="text-muted-foreground flex flex-col items-center gap-2 rounded-xl border border-dashed px-4 py-6 text-center text-sm">
    <span class="bg-muted flex size-10 items-center justify-center rounded-full">
        <Icon class="size-5" />
    </span>
    <p>{text}</p>
</div>
