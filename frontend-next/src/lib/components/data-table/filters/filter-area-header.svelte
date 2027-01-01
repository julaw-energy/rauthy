<script lang="ts" generics="TData extends RowData">
    import { tx } from '$lib/text';
    import {FunnelX} from "@lucide/svelte";
    import {Button} from "@/components/ui/button";
    import type {FeaturedColumn} from "../data-table-features";
    import type {RowData} from "@tanstack/svelte-table";

    let {
        column
    }: {
        column: FeaturedColumn<TData>;
    } = $props();

    // the translated sentence has the column name somewhere inside it, so split around a marker
    let [before, after] = $derived(tx('dtFilterHeader', { name: '\u0000' }).split('\u0000'));
</script>

<div class="flex items-center justify-between text-sm font-medium">
    <span>{before}<span class="underline italic">{column.columnDef.header ?? column.id}</span>{after}</span>

    {#if column.getIsFiltered()}
        <Button
                variant="ghost"
                size="sm"
                class="px-2 w-fit text-destructive hover:bg-destructive/80 dark:hover:bg-destructive/50"
                onclick={() => column.setFilterValue(undefined)}
        >
            <FunnelX class="size-4" />
            Clear
        </Button>
    {/if}
</div>