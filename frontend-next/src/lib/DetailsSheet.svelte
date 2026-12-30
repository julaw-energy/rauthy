<script lang="ts">
    import type { Snippet } from 'svelte';
    import * as Sheet from '$lib/components/ui/sheet';
    import { Button } from '$lib/components/ui/button';
    import { ArrowLeft } from '@lucide/svelte';
    import { page } from '$app/state';
    import { rememberScroll } from '$lib/state/navMemory';
    import { MediaQuery } from 'svelte/reactivity';

    // Right-hand drawer used by every list page to show the selected item (deep-linkable by the
    // page via its `?uid=` / `?id=` style param, like the old UI's side-by-side detail pane).
    let {
        open = false,
        title = '',
        onClose,
        wide = false,
        children,
    }: {
        open?: boolean;
        title?: string;
        onClose?: () => void;
        wide?: boolean;
        children: Snippet;
    } = $props();

    // below `sm` the sheet covers the whole screen: it behaves like a page of its own, with a back arrow
    // (what people know from their messengers) instead of the cross
    const small = new MediaQuery('(max-width: 639px)');
</script>

<!-- closing is only a request: the sheet closes once the page drops `open` -->
<Sheet.Root
    bind:open={() => open, o => {
        if (!o) onClose?.();
    }}
>
    <Sheet.Content side="right" showCloseButton={!small.current} class="flex flex-col gap-0 p-0 data-[side=right]:w-full data-[side=right]:sm:max-w-xl {wide ? 'data-[side=right]:lg:max-w-4xl' : 'data-[side=right]:lg:max-w-2xl'}">
        <Sheet.Header class="flex-row items-center gap-2 border-b p-4 {small.current ? 'pl-2' : 'pr-12'}">
            {#if small.current}
                <Button variant="ghost" size="icon" aria-label="Back" title="Back" onclick={() => onClose?.()}>
                    <ArrowLeft class="size-5" />
                </Button>
            {/if}
            <Sheet.Title class="min-w-0 flex-1 truncate">{title}</Sheet.Title>
        </Sheet.Header>
        <!-- like the split view of the lists (ListDetails): a page with a tab bar keeps its heading and tabs in
             place and only the tab's content scrolls, see `data-ld-scroll` in layout.css -->
        <div class="min-h-0 flex-1 overflow-y-auto p-4" data-ld-scroll {@attach rememberScroll(() => `sheet:${page.url.pathname}${page.url.search}`)}>
            {@render children()}
        </div>
    </Sheet.Content>
</Sheet.Root>
