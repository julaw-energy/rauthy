<!--
The picture of a list entry: the uploaded logo if there is one, else an icon, else the initials.
Circles are people, rounded squares are apps and services.
-->
<script lang="ts">
    import type { Component } from 'svelte';
    import { stringHue } from '$lib/stringHue';

    let {
        name,
        image,
        icon: Icon,
        round = false,
    }: {
        name: string;
        /** shown instead of the icon / initials, unless it can not be loaded */
        image?: string;
        icon?: Component<{ class?: string }>;
        round?: boolean;
    } = $props();

    let failed = $state(false);

    // "billing_app" -> "BA", "grafana" -> "GR"
    let initials = $derived.by(() => {
        const words = name.split(/[^\p{L}\p{N}]+/u).filter(Boolean);
        const chars = words.length > 1 ? words[0][0] + words[1][0] : (words[0] ?? name).slice(0, 2);
        return chars.toUpperCase();
    });
</script>

<span
    class="relative flex size-9 shrink-0 items-center justify-center overflow-hidden font-mono text-xs font-semibold text-white select-none {round ? 'rounded-full' : 'rounded-lg'}"
    style:background-color="hsl({stringHue(initials)}, 50%, 50%)"
    aria-hidden="true"
>
    {#if Icon}
        <Icon class="size-4" />
    {:else}
        {initials}
    {/if}
    {#if image && !failed}
        <!-- on white, so a dark logo stays visible in the dark theme -->
        <img src={image} alt="" loading="lazy" class="absolute inset-0 h-full w-full bg-white object-contain" onerror={() => (failed = true)} />
    {/if}
</span>
