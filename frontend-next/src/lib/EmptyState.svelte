<script lang="ts">
    import type { Component, Snippet } from 'svelte';
    import * as Empty from '$lib/components/ui/empty';

    // What a list or a details pane says while it has nothing to show: an icon for the entity, a title,
    // an optional description and optional buttons (the children).
    let {
        icon: Icon,
        text,
        description,
        outline = true,
        children,
    }: {
        icon: Component<{ class?: string }>;
        /** the title */
        text?: string;
        description?: string;
        /** dashed frame, for lists inside a page; off for a whole pane */
        outline?: boolean;
        children?: Snippet;
    } = $props();
</script>

<Empty.Root class={outline ? 'border border-dashed' : ''}>
    <Empty.Header>
        <Empty.Media variant="icon"><Icon /></Empty.Media>
        {#if text}
            <Empty.Title>{text}</Empty.Title>
        {/if}
        {#if description}
            <Empty.Description>{description}</Empty.Description>
        {/if}
    </Empty.Header>
    {#if children}
        <Empty.Content class="flex-row justify-center gap-2">
            {@render children()}
        </Empty.Content>
    {/if}
</Empty.Root>
