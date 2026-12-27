<script lang="ts">
    import type { Snippet } from 'svelte';
    import { brand } from '$lib/appName.svelte';

    // A titled, bordered group of related settings inside a long form. Like upstream's `Section`, the
    // description is visible text under the heading, and `actions` sit on the right of the heading
    // (a switch, a button).
    let {
        title,
        desc,
        actions,
        children,
    }: {
        title?: string;
        /** may contain HTML, it comes from the (trusted) i18n texts */
        desc?: string;
        /** shown on the right of the title, e.g. an "enable" checkbox or a "Generate" button */
        actions?: Snippet;
        children: Snippet;
    } = $props();

    // the texts are written with the product name, show the name this service is branded with
    let text = $derived(desc?.replace(/\bRauthy\b/g, () => brand.name));
</script>

<section class="grid gap-3 rounded-xl border p-3 sm:p-4" aria-label={title}>
    {#if title || actions}
        <header class="flex flex-wrap items-center justify-between gap-2">
            {#if title}<h4 class="text-base font-semibold">{title}</h4>{/if}
            {@render actions?.()}
        </header>
    {/if}
    {#if text}
        <p class="text-muted-foreground text-sm">{@html text}</p>
    {/if}
    {@render children()}
</section>
