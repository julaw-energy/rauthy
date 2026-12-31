<script lang="ts">
    import { tx } from '$lib/text';
    import { EVENT_LEVELS, EVENT_TYPES } from '$utils/constants';
    import type { EventLevel, EventResponse, EventsRequest, EventType } from '$api/types/events.ts';
    import { fetchPost } from '$api/fetch';
    import Options from '$lib5/Options.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import InputDateTimeCombo from '$lib5/form/InputDateTimeCombo.svelte';
    import { fmtDateInput, fmtTimeInput, unixTsFromLocalDateTime } from '$utils/form';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import { Bell, ChevronDown, ChevronLeft, ChevronRight, RefreshCw, SlidersHorizontal } from '@lucide/svelte';
    import Event from './Event.svelte';
    import { Button } from '$lib/components/ui/button';
    import { useTrigger } from '$lib/state/callback.svelte';
    import DataTable from '$lib/components/data-table/data-table.svelte';
    import { dateCol, textCol } from '$lib/components/data-table/columns';
    import type { FeaturedColumnDef } from '$lib/components/data-table/data-table-features';
    import { eventColor } from '$utils/helpers';

    let ta = useI18nAdmin();

    let refOpts: undefined | HTMLButtonElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => refOpts?.focus());

    let events: EventResponse[] = $state([]);

    // start a day back: "from now" always listed nothing for the archive
    const dayAgo = new Date(Date.now() - 24 * 60 * 60 * 1000);
    let fromDate = $state(fmtDateInput(dayAgo));
    let fromTime = $state(fmtTimeInput(dayAgo));
    let untilDate: undefined | string = $state('');
    let untilTime = $state('--:--');
    let level: EventLevel = $state('info');
    let typ: EventType = $state(EVENT_TYPES[0] as EventType);
    let fetching = $state(false);

    // the filters are one collapsible section: open on a wide screen, closed on a phone so the list is not pushed away
    let filtersOpen = $state(typeof window !== 'undefined' && window.innerWidth >= 768);

    // phones list the events as cards: all of them are loaded, so the pages are cut here
    const CARDS_PER_PAGE = 20;
    let cardPage = $state(1);
    let cardPages = $derived(Math.max(1, Math.ceil(events.length / CARDS_PER_PAGE)));
    let cardsShown = $derived(events.toSorted((a, b) => b.timestamp - a.timestamp).slice((Math.min(cardPage, cardPages) - 1) * CARDS_PER_PAGE, Math.min(cardPage, cardPages) * CARDS_PER_PAGE));

    const columns: FeaturedColumnDef<EventResponse>[] = [
        dateCol<EventResponse>('timestamp', 'Timestamp', { ms: true }),
        textCol<EventResponse>('level', 'Level', {
            size: 110,
            cell: ({ getValue }) => getValue() as string,
        }),
        textCol<EventResponse>('typ', 'Type', { size: 190 }),
        textCol<EventResponse>('text', 'Content', { size: 360 }),
        textCol<EventResponse>('ip', 'IP', { size: 150 }),
    ];

    $effect(() => {
        // re-fetch whenever any filter changes
        fromDate;
        fromTime;
        untilDate;
        untilTime;
        level;
        typ;
        fetchData();
    });

    async function fetchData() {
        let from = unixTsFromLocalDateTime(fromDate, fromTime);
        if (!from) {
            console.error('from ts invalid', from);
            return;
        }
        let until: undefined | number;
        if (untilDate && untilTime) {
            until = unixTsFromLocalDateTime(untilDate, untilTime);
        }

        let payload: EventsRequest = {
            from,
            until,
            level,
            typ: typ !== EVENT_TYPES[0] ? typ : undefined,
        };
        fetching = true;
        cardPage = 1;
        let res = await fetchPost<EventResponse[]>('/auth/v1/events', payload);
        if (res.body) {
            events = res.body;
        } else {
            console.error(res.error);
        }
        fetching = false;
    }
</script>

<ContentAdmin>
    <div id="archive" class="grid min-h-0 gap-4">
        <section class="bg-card rounded-xl border">
            <button
                type="button"
                class="hover:bg-muted/40 flex w-full items-center gap-2 rounded-xl p-3 text-left text-sm font-medium"
                aria-expanded={filtersOpen}
                onclick={() => (filtersOpen = !filtersOpen)}
            >
                <SlidersHorizontal class="size-4" />
                Filters
                <span class="text-muted-foreground font-normal">({level}{typ !== EVENT_TYPES[0] ? `, ${typ}` : ''})</span>
                <ChevronDown class="ml-auto size-4 transition-transform {filtersOpen ? 'rotate-180' : ''}" />
            </button>
            {#if filtersOpen}
                <div class="grid gap-4 border-t p-4 md:grid-cols-2 xl:grid-cols-4">
                    <InputDateTimeCombo label={ta.common.from} bind:value={fromDate} bind:timeValue={fromTime} withTime />
                    <InputDateTimeCombo
                        label={ta.common.until}
                        bind:value={untilDate}
                        bind:timeValue={untilTime}
                        withTime
                        withDelete
                    />
                    <div class="grid gap-1.5">
                        <span class="text-sm font-medium">{ta.events.eventLevel}</span>
                        <Options bind:ref={refOpts} ariaLabel={ta.events.eventLevel} options={EVENT_LEVELS} bind:value={level} />
                    </div>
                    <div class="grid gap-1.5">
                        <span class="text-sm font-medium">{ta.events.eventType}</span>
                        <Options ariaLabel={ta.events.eventType} options={EVENT_TYPES} bind:value={typ} />
                    </div>
                </div>
            {/if}
        </section>

        <!-- phones: cards like the live events list, the table would need sideways scrolling -->
        <div class="grid gap-2 md:hidden">
            <div class="flex items-center justify-between gap-2 text-sm">
                <span class="text-muted-foreground">{tx('total', { n: events.length })}</span>
                <Button variant="ghost" size="icon-sm" aria-label={tx('refresh')} title={tx('refresh')} disabled={fetching} onclick={fetchData}>
                    <RefreshCw class="size-4 {fetching ? 'animate-spin' : ''}" />
                </Button>
            </div>
            {#if events.length === 0 && !fetching}
                <p class="text-muted-foreground px-1 text-sm">No events match the current filters.</p>
            {/if}
            <div class="grid gap-1.5">
                {#each cardsShown as event (event.id)}
                    <Event {event} />
                {/each}
            </div>
            {#if events.length > CARDS_PER_PAGE}
                <div class="flex items-center justify-between gap-2 text-sm">
                    <Button variant="ghost" size="icon-sm" aria-label={tx('previousPage')} title={tx('previousPage')} disabled={cardPage <= 1} onclick={() => (cardPage = Math.min(cardPage, cardPages) - 1)}>
                        <ChevronLeft class="size-4" />
                    </Button>
                    <span class="tabular-nums">{Math.min(cardPage, cardPages)} / {cardPages}</span>
                    <Button variant="ghost" size="icon-sm" aria-label={tx('nextPage')} title={tx('nextPage')} disabled={cardPage >= cardPages} onclick={() => (cardPage = Math.min(cardPage, cardPages) + 1)}>
                        <ChevronRight class="size-4" />
                    </Button>
                </div>
            {/if}
        </div>

        <div class="max-md:hidden">
        <DataTable
            data={events}
            {columns}
            clientSide
            searchable
            getRowId={e => e.id}
            {fetching}
            onFetch={fetchData}
            emptyText="No events found"
            emptyState
            emptyIcon={Bell}
            emptyTitle={tx('emptyEventsT')}
            emptyDescription={tx('emptyEventsD')}
            initialSorting={[{ id: 'timestamp', desc: true }]}
        />
        </div>
    </div>
</ContentAdmin>
