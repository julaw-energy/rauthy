<script lang="ts">
    import { EVENT_LEVELS, EVENT_TYPES } from '$utils/constants';
    import type { EventLevel, EventResponse, EventsRequest, EventType } from '$api/types/events.ts';
    import { fetchPost } from '$api/fetch';
    import Options from '$lib5/Options.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import InputDateTimeCombo from '$lib5/form/InputDateTimeCombo.svelte';
    import { fmtDateInput, fmtTimeInput, unixTsFromLocalDateTime } from '$utils/form';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import { Bell, ChevronDown, SlidersHorizontal } from '@lucide/svelte';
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

    // on a phone the filters sit behind a button, so the table is not pushed off the screen
    let filtersOpen = $state(false);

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
        <Button class="md:hidden" variant="outline" size="sm" aria-expanded={filtersOpen} onclick={() => (filtersOpen = !filtersOpen)}>
            <SlidersHorizontal class="size-4" />Filters<span class="text-muted-foreground font-normal">({level}{typ !== EVENT_TYPES[0] ? `, ${typ}` : ''})</span>
            <ChevronDown class="ml-auto size-4 transition-transform {filtersOpen ? 'rotate-180' : ''}" />
        </Button>
        <div class="bg-card grid gap-4 rounded-xl border p-4 md:grid-cols-2 xl:grid-cols-4 {filtersOpen ? '' : 'max-md:hidden'}">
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
            emptyTitle="No events"
            emptyDescription="No events match the current filters. Change the filters, or refresh if you expect some to be here."
            initialSorting={[{ id: 'timestamp', desc: true }]}
        />
    </div>
</ContentAdmin>
