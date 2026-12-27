<script lang="ts">
    import { ChevronLeft, ChevronRight } from '@lucide/svelte';
    import { tick } from 'svelte';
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
    let outerRef: undefined | HTMLElement = $state();

    // `wrap`: the biggest size that still fits the row wins, instead of fixed breakpoints that
    // squeezed the tabs although there was room left (padding, text), smallest last
    const DENSITIES = ['px-3.5', 'px-2.5', 'px-2 text-[13px]', 'px-1.5 text-xs', 'px-1 text-xs'];
    let density = $state(0);
    let fitting = false;

    async function fit() {
        if (!wrap || !ref || !outerRef || fitting) return;
        fitting = true;
        try {
            for (let i = 0; i < DENSITIES.length; i++) {
                density = i;
                await tick();
                // the frame has a border and 4px padding on both sides
                if (ref.scrollWidth <= outerRef.clientWidth - 10) break;
            }
        } finally {
            fitting = false;
        }
    }

    $effect(() => {
        // also when the tabs themselves change (another user, other language)
        tabs;
        if (!wrap || !outerRef) return;
        fit();
        const observer = new ResizeObserver(() => fit());
        observer.observe(outerRef);
        return () => observer.disconnect();
    });

    // more tabs than fit: an arrow on the side that has more tabs hides behind it, so it is clear that the bar scrolls
    let canLeft = $state(false);
    let canRight = $state(false);
    $effect(() => {
        const el = ref;
        if (!el) return;
        const update = () => {
            canLeft = el.scrollLeft > 4;
            canRight = el.scrollWidth - el.clientWidth - el.scrollLeft > 4;
        };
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

    // keep the chosen tab in view, also when it was picked from outside
    $effect(() => {
        selected;
        const el = ref;
        if (!el) return;
        requestAnimationFrame(() => {
            const tab = el.querySelector<HTMLElement>('[data-state=active]');
            if (!tab) return;
            const left = tab.offsetLeft - el.offsetLeft;
            if (left < el.scrollLeft) el.scrollTo({ left: left - 40 });
            else if (left + tab.offsetWidth > el.scrollLeft + el.clientWidth)
                el.scrollTo({ left: left + tab.offsetWidth - el.clientWidth + 40 });
        });
    });

    function scrollTabs(dir: -1 | 1) {
        ref?.scrollBy({ left: dir * ref.clientWidth * 0.6, behavior: 'smooth' });
    }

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
<div bind:this={outerRef} class="max-w-full">
<div
    class="bg-muted/60 relative max-w-full rounded-xl border p-1 {center ? 'mx-auto w-fit' : 'w-fit'}"
    style:width={width !== 'inherit' ? width : undefined}
>
    <!-- no button box: a plain chevron over the faded edge, so it reads as part of the row -->
    {#if canLeft}
        <button
            type="button"
            tabindex="-1"
            aria-hidden="true"
            class="text-muted-foreground hover:text-foreground absolute top-1 bottom-1 left-1 z-10 flex w-6 cursor-pointer items-center justify-start pl-0.5"
            onclick={() => scrollTabs(-1)}
        >
            <ChevronLeft class="size-4" />
        </button>
    {/if}
    {#if canRight}
        <button
            type="button"
            tabindex="-1"
            aria-hidden="true"
            class="text-muted-foreground hover:text-foreground absolute top-1 right-1 bottom-1 z-10 flex w-6 cursor-pointer items-center justify-end pr-0.5"
            onclick={() => scrollTabs(1)}
        >
            <ChevronRight class="size-4" />
        </button>
    {/if}
    <div
        bind:this={ref}
        class="tabs-scroll overflow-x-auto overflow-y-hidden"
        style:mask-image={canLeft || canRight
            ? `linear-gradient(to right, ${canLeft ? 'transparent, #000 1.75rem' : '#000, #000'}, ${canRight ? '#000 calc(100% - 1.75rem), transparent' : '#000, #000'})`
            : undefined}
    >
        <Tabs.Root bind:value={selected}>
            <!-- one look for every horizontal tab bar: a framed bar, the active tab filled with the primary color -->
            <Tabs.List class="h-auto! gap-1 rounded-none border-0 bg-transparent p-0">
                {#each tabs as tab (tab)}
                    <Tabs.Trigger
                        value={tab}
                        class="text-muted-foreground hover:bg-accent hover:text-foreground data-[state=active]:bg-primary! data-[state=active]:text-primary-foreground! h-8! cursor-pointer rounded-lg data-[state=active]:font-semibold data-[state=active]:shadow-sm {wrap ? `flex-none! transition-none! ${DENSITIES[density]}` : 'px-3.5'}"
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
