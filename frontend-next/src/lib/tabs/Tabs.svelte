<script lang="ts">
    import * as Tabs from '$lib/components/ui/tabs';

    let {
        tabs,
        selected = $bindable(''),
        center = false,
        width = 'inherit',
        focusFirst = $bindable(),
        onDown,
    }: {
        tabs: string[];
        selected: string;
        borderRadius?: string;
        center?: boolean;
        width?: string;
        focusFirst?: () => void;
        onDown?: () => void;
    } = $props();

    let ref: undefined | HTMLElement = $state();

    $effect(() => {
        focusFirst = () => ref?.querySelector<HTMLElement>('[role=tab]')?.focus();
    });
</script>

<!--
`mx-auto w-max` instead of `flex justify-center`: centering with flex cuts off the START of a row
that is wider than the screen, and that part can not be scrolled to (the first tabs were lost on phones)
-->
<div bind:this={ref} class="max-w-full overflow-x-auto overflow-y-hidden" style:width={width !== 'inherit' ? width : undefined}>
    <Tabs.Root bind:value={selected} class={center ? 'mx-auto w-max' : ''}>
        <!-- one look for every horizontal tab bar: a framed bar, the active tab filled with the primary color -->
        <Tabs.List class="bg-muted/60 h-auto! gap-1 rounded-xl border p-1">
            {#each tabs as tab (tab)}
                <Tabs.Trigger
                    value={tab}
                    class="text-muted-foreground hover:bg-accent hover:text-foreground data-[state=active]:bg-primary! data-[state=active]:text-primary-foreground! h-8! cursor-pointer rounded-lg px-3.5 data-[state=active]:font-semibold data-[state=active]:shadow-sm"
                    onkeydown={(ev) => ev.code === 'ArrowDown' && onDown?.()}
                >
                    {tab}
                </Tabs.Trigger>
            {/each}
        </Tabs.List>
    </Tabs.Root>
</div>
