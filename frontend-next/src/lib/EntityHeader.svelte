<script lang="ts">
    import type { Component, Snippet } from 'svelte';
    import EntryAvatar from '$lib/EntryAvatar.svelte';

    // The heading of a details pane, the same on every page: the picture of the entry, its name with a line
    // below, and the actions (Delete, ...) on the right. On a narrow screen the actions wrap below the name.
    let {
        title,
        subtitle,
        image,
        icon,
        round = false,
        leading,
        actions,
    }: {
        title: string;
        subtitle?: string;
        /** logo or picture; else the icon; else the initials of the title */
        image?: string;
        icon?: Component<{ class?: string }>;
        round?: boolean;
        /** replaces the picture, e.g. a picture the user can change */
        leading?: Snippet;
        actions?: Snippet;
    } = $props();
</script>

<div class="mb-4 flex flex-wrap items-center gap-x-4 gap-y-2">
    {#if leading}
        {@render leading()}
    {:else}
        <EntryAvatar name={title} {image} {icon} {round} />
    {/if}
    <div class="min-w-0 flex-1 basis-40">
        <h2 class="truncate text-xl font-semibold">{title}</h2>
        {#if subtitle}
            <p class="text-muted-foreground truncate text-sm">{subtitle}</p>
        {/if}
    </div>
    {@render actions?.()}
</div>
