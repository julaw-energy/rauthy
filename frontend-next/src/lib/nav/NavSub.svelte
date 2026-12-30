<script lang="ts">
    import type { Snippet } from 'svelte';

    // Secondary navigation: a vertical list on wide screens, wrapped rows on small ones (no sideways scrolling).
    let {
        children,
        buttonTiles,
        buttonTilesAriaControls,
    }: {
        width?: string;
        paddingTop?: string;
        collapseButtonThreshold?: number;
        thresholdNavSub?: number;
        children: Snippet;
        buttonTiles?: Snippet;
        buttonTilesAriaControls?: string;
    } = $props();
</script>

<nav class="bg-background shrink-0 md:w-48 md:overflow-y-auto">
    <div class="flex flex-wrap gap-1 pb-1 md:flex-col md:flex-nowrap">
        {@render children()}
        {#if buttonTiles}
            <ul aria-controls={buttonTilesAriaControls} class="flex gap-1 md:flex-col">
                {@render buttonTiles()}
            </ul>
        {/if}
    </div>
</nav>
