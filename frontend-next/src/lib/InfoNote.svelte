<script lang="ts">
    import { Info } from '@lucide/svelte';
    import type { Snippet } from 'svelte';

    // A small highlighted hint box for forms: icon, short text, optional bold lead-in.
    let { children }: { children: Snippet } = $props();
</script>

<div
    class="bg-primary/5 border-primary/20 flex min-w-0 items-start gap-2 rounded-xl border px-3 py-2 text-sm"
    role="note"
>
    <Info class="text-primary mt-0.5 size-4 shrink-0" />
    <div class="min-w-0 [overflow-wrap:anywhere]">{@render children()}</div>
</div>
