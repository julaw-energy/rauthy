<script lang="ts">
    import * as Tabs from '$lib/components/ui/tabs';

    let {
        tabs,
        selected = $bindable(''),
        center = false,
        width = 'inherit',
        focusFirst = $bindable(),
        onDown,
        wrap = false,
    }: {
        tabs: string[];
        selected: string;
        borderRadius?: string;
        center?: boolean;
        width?: string;
        focusFirst?: () => void;
        onDown?: () => void;
        /** many tabs: tighten them in a narrow pane before they scroll sideways inside the frame */
        wrap?: boolean;
    } = $props();

    let ref: undefined | HTMLElement = $state();

    // more tabs than fit: the right edge fades out until the bar is scrolled to its end
    let fadeEnd = $state(false);
    $effect(() => {
        const el = ref;
        if (!el) return;
        const update = () => (fadeEnd = el.scrollWidth - el.clientWidth - el.scrollLeft > 4);
        update();
        el.addEventListener('scroll', update, { passive: true });
        const observer = new ResizeObserver(update);
        observer.observe(el);
        if (el.firstElementChild) observer.observe(el.firstElementChild);
        return () => {
            el.removeEventListener('scroll', update);
            observer.disconnect();
        };
    });

    $effect(() => {
        focusFirst = () => {
            // whoever walks a list with the arrow keys keeps the focus there
            if (document.activeElement?.closest('[data-entry-list]')) return;
            ref?.querySelector<HTMLElement>('[role=tab]')?.focus();
        };
    });
</script>

<!--
`mx-auto w-max` instead of `flex justify-center`: centering with flex cuts off the START of a row
that is wider than the screen, and that part can not be scrolled to (the first tabs were lost on phones)
-->
<!-- the frame stays put, the tabs inside it scroll: a bar wider than the screen keeps its round border -->
<!-- the container for the queries is the outer block: a container has no width of its own, so it can not be the fit-content frame -->
<div class="max-w-full {wrap ? '@container' : ''}">
<div
    class="bg-muted/60 max-w-full rounded-xl border p-1 {center ? 'mx-auto w-fit' : 'w-fit'}"
    style:width={width !== 'inherit' ? width : undefined}
>
    <div
        bind:this={ref}
        class="tabs-scroll overflow-x-auto overflow-y-hidden"
        style:mask-image={fadeEnd ? 'linear-gradient(to right, #000 calc(100% - 2rem), transparent)' : undefined}
    >
        <Tabs.Root bind:value={selected}>
            <!-- one look for every horizontal tab bar: a framed bar, the active tab filled with the primary color -->
            <Tabs.List class="h-auto! gap-1 rounded-none border-0 bg-transparent p-0 {wrap ? '@max-3xl:gap-0.5' : ''}">
                {#each tabs as tab (tab)}
                    <Tabs.Trigger
                        value={tab}
                        class="text-muted-foreground hover:bg-accent hover:text-foreground data-[state=active]:bg-primary! data-[state=active]:text-primary-foreground! h-8! cursor-pointer rounded-lg px-3.5 data-[state=active]:font-semibold data-[state=active]:shadow-sm {wrap ? 'flex-none! @max-3xl:px-2 @max-3xl:text-[13px] @max-[40rem]:px-1 @max-[40rem]:text-xs' : ''}"
                        onkeydown={(ev) => ev.code === 'ArrowDown' && onDown?.()}
                    >
                        {tab}
                    </Tabs.Trigger>
                {/each}
            </Tabs.List>
        </Tabs.Root>
    </div>
</div>
</div>
