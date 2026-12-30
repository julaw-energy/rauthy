<script lang="ts">
    import type { Snippet } from 'svelte';
    import { page } from '$app/state';
    import * as Sidebar from '$lib/components/ui/sidebar';
    import { useTrigger } from '$lib/state/callback.svelte';
    import { memRead, memWrite } from '$lib/state/navMemory';

    let {
        route,
        icon,
        highlightIncludes,
        params = '',
        children,
    }: {
        compact?: boolean;
        params?: string;
        route: string;
        icon: Snippet<[string]>;
        highlightIncludes?: string;
        children: Snippet;
    } = $props();

    const urlPrefix = '/auth/v1/admin';
    const sidebar = Sidebar.useSidebar();
    let tr = useTrigger();

    let active = $derived(
        highlightIncludes ? page.url.pathname.includes(highlightIncludes) : page.url.pathname.startsWith(`${urlPrefix}${route}`),
    );

    // The last page of this section in this browser tab (path and query, e.g. the open client). It is read
    // after mount, because the static pre-rendering has no storage and a changed `href` is not repaired.
    let remembered = $state('');
    $effect(() => {
        if (active) {
            memWrite(`last:${route}`, `${page.url.pathname}${page.url.search}`);
        } else {
            remembered = memRead(`last:${route}`) ?? '';
        }
    });
    let href = $derived(!active && remembered ? remembered : `${urlPrefix}${route}${params}`);

    function onclick() {
        if (sidebar.isMobile) sidebar.setOpenMobile(false);
        // the focus trigger is set by the page we navigate to -> wait until it exists
        requestAnimationFrame(() => setTimeout(() => tr.trigger('navMain'), 100));
    }
</script>

<Sidebar.MenuItem>
    <!-- the default active state (`sidebar-accent`) is only a few % off the background, so use the primary color -->
    <Sidebar.MenuButton
        isActive={active}
        tooltipContent={undefined}
        class="data-active:bg-primary data-active:text-primary-foreground data-active:hover:bg-primary data-active:hover:text-primary-foreground data-active:font-medium"
    >
        {#snippet child({ props })}
            <a {...props} {href} {onclick}>
                {@render icon('1.1rem')}
                <span>{@render children()}</span>
            </a>
        {/snippet}
    </Sidebar.MenuButton>
</Sidebar.MenuItem>
