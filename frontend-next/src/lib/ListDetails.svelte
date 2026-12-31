<!--
A list page in one of two views, picked by the user and remembered per page:
 - `table`: the page's table, the selected entry opens in a sheet on top of it
 - `split`: a narrow list on the left, the selected entry next to it, to click through many entries
Both views render the same `detail` snippet. Small screens always use the table.
-->
<script lang="ts" module>
    export interface ListItem {
        id: string;
        title: string;
        subtitle?: string;
        /** avatar of the entry, unless the page renders its own `leading`: see `EntryAvatar` */
        image?: string;
        icon?: import('svelte').Component<{ class?: string }>;
        round?: boolean;
        /** a short marker at the right of the entry, like "default" */
        badge?: string;
        /** greyed out, for what is disabled or expired */
        muted?: boolean;
        /** what the list can be sorted by, name -> value: the list shows a "sort by" when entries have it */
        sort?: Record<string, string | number>;
    }
</script>

<script lang="ts">
    import { tx } from '$lib/text';
    import { tick, untrack, type Snippet } from 'svelte';
    import { MediaQuery } from 'svelte/reactivity';
    import { afterNavigate } from '$app/navigation';
    import { page as appPage } from '$app/state';
    import { memReadJson, memWriteJson, rememberScroll } from '$lib/state/navMemory';
    import { ArrowDownNarrowWide, ArrowUpNarrowWide, ChevronLeft, ChevronRight, Columns2, List, MousePointerClick, Search, Table2 } from '@lucide/svelte';
    import * as Select from '$lib/components/ui/select';
    import { Input } from '$lib/components/ui/input';
    import { Button } from '$lib/components/ui/button';
    import DetailsSheet from '$lib/DetailsSheet.svelte';
    import EmptyState from '$lib/EmptyState.svelte';
    import EntryAvatar from '$lib/EntryAvatar.svelte';
    import UnsavedDialog from '$lib/UnsavedDialog.svelte';
    import { guard } from '$lib/unsaved.svelte';
    import { fitWindow } from '$lib/fitWindow';

    let {
        id,
        items,
        selected,
        onSelect,
        title = '',
        table,
        detail,
        actions,
        search,
        leading,
        server,
        header = true,
    }: {
        /** remembers the chosen view */
        id: string;
        items: ListItem[];
        selected?: string;
        /** `undefined` closes the entry */
        onSelect: (id?: string) => void;
        /** heading of the sheet */
        title?: string;
        /** gets the view switch, to place it in its toolbar */
        table: Snippet<[Snippet]>;
        /** rendered while `selected` is set */
        detail: Snippet;
        /** extra buttons above the list of the split view, like "Add new" */
        actions?: Snippet;
        /** replaces the built-in search of the list, if the page searches on its own */
        search?: Snippet;
        leading?: Snippet<[ListItem]>;
        /** the name of the selected entry above its details, unless the details bring their own */
        header?: boolean;
        /** set when the server pages: `items` is one page only, `go` fetches another one */
        server?: {
            page: number;
            pageSize: number;
            total: number;
            fetching: boolean;
            go: (page: number, pageSize: number) => void;
        };
    } = $props();

    const storageKey = `rauthy.view.${untrack(() => id)}`;
    const wideScreen = new MediaQuery('(min-width: 1024px)');
    // without a saved choice: the table on a wide screen, the list on a small one
    const saved = localStorage.getItem(storageKey);
    let view = $state(saved ? (saved === 'split' ? 'split' : 'table') : wideScreen.current ? 'table' : 'split');
    let isSplit = $derived(view === 'split' && wideScreen.current);
    // 'split' on a small screen: the list alone, the entry opens in the sheet
    let isList = $derived(view === 'split' && !wideScreen.current);

    function setView(next: string) {
        if (next === view) return;
        guard(() => {
            view = next;
            localStorage.setItem(storageKey, next);
        });
    }

    // search, order and page size of the list are remembered for this browser tab
    const memKey = untrack(() => `list:${appPage.url.pathname}`);
    const memSaved = memReadJson<{ q: string; by: string; up: boolean; size: number }>(memKey);
    let query = $state(memSaved?.q ?? '');

    // Sorting: when the entries bring `sort` values. Not with an own `search` (that page sorts on its own) and not
    // when the server pages, since `items` is one page only then.
    let sortOptions = $derived(search || server ? [] : Object.keys(items.find(i => i.sort)?.sort ?? {}));
    let sortBy = $state(memSaved?.by ?? '');
    let sortUp = $state(memSaved?.up ?? true);
    let sortKey = $derived(sortOptions.includes(sortBy) ? sortBy : sortOptions[0]);
    let ordered = $derived.by(() => {
        if (!sortKey) return items;
        const dir = sortUp ? 1 : -1;
        return items.toSorted((x, y) => {
            const a = x.sort?.[sortKey] ?? '';
            const b = y.sort?.[sortKey] ?? '';
            if (typeof a === 'number' && typeof b === 'number') return (a - b) * dir;
            return String(a).localeCompare(String(b), undefined, { numeric: true, sensitivity: 'base' }) * dir;
        });
    });

    let shown = $derived.by(() => {
        const q = query.trim().toLowerCase();
        if (!q || search) return ordered;
        return ordered.filter(i => `${i.title} ${i.subtitle ?? ''} ${i.badge ?? ''} ${i.id}`.toLowerCase().includes(q));
    });

    // paging of the list, done here unless the server does it
    const PAGE_SIZES = [10, 20, 50, 100];
    let localSize = $state(memSaved?.size ?? 20);
    $effect(() => {
        memWriteJson(memKey, { q: query, by: sortBy, up: sortUp, size: localSize });
    });
    let localPage = $state(1);
    let pageSize = $derived(server?.pageSize ?? localSize);
    let total = $derived(server?.total ?? shown.length);
    let current = $derived(items.find(i => i.id === selected));
    let pages = $derived(Math.max(1, Math.ceil(total / pageSize)));
    let page = $derived(server?.page ?? Math.min(localPage, pages));
    let pageItems = $derived(server ? shown : shown.slice((page - 1) * pageSize, page * pageSize));

    // open on the page of the selected entry (deep link, search, another page size)
    let count = $derived(shown.length);
    $effect(() => {
        [count, selected, localSize];
        untrack(() => {
            const at = shown.findIndex(i => i.id === selected);
            localPage = at < 0 ? 1 : Math.floor(at / localSize) + 1;
        });
    });

    function goTo(next: number, size = pageSize) {
        if (server) server.go(next, size);
        else {
            localSize = size;
            localPage = next;
        }
    }

    const select = (next?: string) => next !== selected && guard(() => onSelect(next));

    let list: undefined | HTMLUListElement = $state();
    const focusEntry = (entry: string) => list?.querySelector<HTMLElement>(`[data-id="${CSS.escape(entry)}"]`)?.focus();
    // picking an entry changes the address, and that navigation drops the focus
    afterNavigate(() => {
        const entry = selected;
        if (entry && document.activeElement === document.body) tick().then(() => focusEntry(entry));
    });

    // arrow keys walk the list
    function onkeydown(ev: KeyboardEvent) {
        if (isList || (ev.key !== 'ArrowDown' && ev.key !== 'ArrowUp')) return;
        ev.preventDefault();
        const at = shown.findIndex(i => i.id === selected);
        const next = shown[at + (ev.key === 'ArrowDown' ? 1 : -1)];
        if (!next) return;
        select(next.id);
        // the next entry may be on the next page, which is rendered first
        tick().then(() => focusEntry(next.id));
    }
</script>

{#snippet viewSwitch()}
    <div class="flex shrink-0 gap-0.5 rounded-lg border p-0.5" role="group" aria-label="View">
        {#each [{ name: 'table', label: tx('tableView'), icon: Table2 }, { name: 'split', label: wideScreen.current ? tx('splitView') : tx('listView'), icon: wideScreen.current ? Columns2 : List }] as v (v.name)}
            <Button
                size="icon-sm"
                variant={view === v.name ? 'default' : 'ghost'}
                aria-label={v.label}
                aria-pressed={view === v.name}
                title={v.label}
                onclick={() => setView(v.name)}
            >
                <v.icon class="size-4" />
            </Button>
        {/each}
    </div>
{/snippet}

{#snippet listColumn()}
    <div class="flex min-h-0 flex-col gap-2 rounded-xl border p-2">
        <div class="flex items-center gap-2">
            {@render viewSwitch()}
            {@render actions?.()}
        </div>
        {#if search}
            {@render search()}
        {:else}
            <div class="relative">
                <Search class="text-muted-foreground pointer-events-none absolute top-1/2 left-2.5 size-4 -translate-y-1/2" />
                <Input class="pl-8" placeholder="Search…" aria-label="Search" bind:value={query} />
            </div>
        {/if}
        {#if sortOptions.length > 0}
            <div class="flex items-center gap-1">
                <Select.Root type="single" value={sortKey} onValueChange={v => (sortBy = v)}>
                    <Select.Trigger size="sm" class="min-w-0" aria-label={tx('sortBy')} title={tx('sortBy')}>
                        <span class="truncate">{sortKey}</span>
                    </Select.Trigger>
                    <Select.Content>
                        {#each sortOptions as o (o)}
                            <Select.Item value={o} label={o}>{o}</Select.Item>
                        {/each}
                    </Select.Content>
                </Select.Root>
                <Button variant="ghost" size="icon-sm" aria-label={sortUp ? tx('ascending') : tx('descending')} title={sortUp ? tx('ascending') : tx('descending')} onclick={() => (sortUp = !sortUp)}>
                    {#if sortUp}<ArrowUpNarrowWide class="size-4" />{:else}<ArrowDownNarrowWide class="size-4" />{/if}
                </Button>
            </div>
        {/if}
        <!-- svelte-ignore a11y_no_noninteractive_element_interactions -->
        <ul class="grid min-h-0 flex-1 grid-cols-[minmax(0,1fr)] content-start gap-1 overflow-x-hidden overflow-y-auto pr-1.5" data-entry-list bind:this={list} {onkeydown} {@attach rememberScroll(() => `list:${memKey}`)}>
            {#each pageItems as item (item.id)}
                <li>
                    <button
                        type="button"
                        data-id={item.id}
                        aria-current={item.id === selected}
                        class="hover:bg-accent aria-[current=true]:border-primary aria-[current=true]:bg-primary/10 flex w-full cursor-pointer items-center gap-2 rounded-lg border border-transparent px-2 py-1.5 text-left text-sm"
                        onclick={() => select(item.id)}
                    >
                        <span class="flex shrink-0 {item.muted ? 'opacity-50' : ''}">
                            {#if leading}
                                {@render leading(item)}
                            {:else}
                                <EntryAvatar name={item.title} image={item.image} icon={item.icon} round={item.round} />
                            {/if}
                        </span>
                        <span class="min-w-0 flex-1">
                            <span class="flex items-center gap-1.5">
                                <span class="truncate font-medium {item.muted ? 'text-muted-foreground' : ''}">{item.title}</span>
                                {#if item.badge}
                                    <span class="text-muted-foreground ml-auto shrink-0 rounded border px-1 text-[10px] leading-4">{item.badge}</span>
                                {/if}
                            </span>
                            {#if item.subtitle}
                                <span class="text-muted-foreground block truncate text-xs">{item.subtitle}</span>
                            {/if}
                        </span>
                    </button>
                </li>
            {:else}
                <li class="text-muted-foreground p-2 text-sm">No results found.</li>
            {/each}
        </ul>
        <div class="flex items-center gap-1 border-t pt-2 text-sm">
            <Button size="icon-sm" variant="ghost" aria-label={tx('previousPage')} title={tx('previousPage')} disabled={page <= 1 || server?.fetching} onclick={() => goTo(page - 1)}>
                <ChevronLeft class="size-4" />
            </Button>
            <span class="whitespace-nowrap tabular-nums">{page} / {pages}</span>
            <Button size="icon-sm" variant="ghost" aria-label={tx('nextPage')} title={tx('nextPage')} disabled={page >= pages || server?.fetching} onclick={() => goTo(page + 1)}>
                <ChevronRight class="size-4" />
            </Button>
            <Select.Root type="single" value={String(pageSize)} onValueChange={v => goTo(1, Number(v))}>
                <Select.Trigger size="sm" class="ml-auto w-fit" aria-label={tx('entriesPerPage')} title={tx('entriesPerPage')}>
                    {pageSize}
                </Select.Trigger>
                <Select.Content>
                    {#each PAGE_SIZES as size (size)}
                        <Select.Item value={String(size)} label={String(size)}>{size}</Select.Item>
                    {/each}
                </Select.Content>
            </Select.Root>
            <span class="text-muted-foreground whitespace-nowrap">{tx('total', { n: total })}</span>
        </div>
    </div>
{/snippet}

<UnsavedDialog />

{#if isSplit}
    <div class="grid min-h-0 grid-cols-[18rem_minmax(0,1fr)] grid-rows-[minmax(0,1fr)] gap-4" {@attach fitWindow('height')}>
        {@render listColumn()}

        <!-- the frame has the padding top and bottom, so the scrollbar ends before the rounded corners -->
        <div class="flex min-h-0 min-w-0 flex-col py-3 pr-1">
            <div class="min-h-0 flex-1 overflow-y-auto py-1 pr-3 pl-4" data-ld-scroll>
                {#if selected}
                    {#if header && current}
                        <div class="ld-head mb-3 flex items-center gap-3">
                            <EntryAvatar name={current.title} image={current.image} icon={current.icon} round={current.round} />
                            <div class="min-w-0">
                                <h2 class="truncate text-lg leading-tight font-semibold">{current.title}</h2>
                                {#if current.subtitle}
                                    <p class="text-muted-foreground truncate text-sm">{current.subtitle}</p>
                                {/if}
                            </div>
                        </div>
                    {/if}
                    {@render detail()}
                {:else}
                    <EmptyState icon={MousePointerClick} description="Pick an entry from the list to see its details." />
                {/if}
            </div>
        </div>
    </div>
{:else if isList}
    <div class="grid min-h-0" {@attach fitWindow('height')}>
        {@render listColumn()}
    </div>
    <DetailsSheet open={!!selected} {title} onClose={() => select(undefined)} wide>
        {#if selected}
            {@render detail()}
        {/if}
    </DetailsSheet>
{:else}
    {@render table(viewSwitch)}
    <DetailsSheet open={!!selected} {title} onClose={() => select(undefined)} wide>
        {#if selected}
            {@render detail()}
        {/if}
    </DetailsSheet>
{/if}
