<!--
A nicer look for the `title` attributes of the whole app. The browser's own tooltip can not be styled, so while
the pointer is over an element with a `title` (or the keyboard focus is on it) the attribute is taken off, and a
tooltip of ours is shown instead; the attribute comes back when the pointer leaves. Nothing has to be changed where a
`title` is set. Mount it once, in the root layout.

For assistive technology: while the tooltip is up, the element points to it with `aria-describedby`, and an icon-only
element (whose title is its only name) gets an `aria-label` meanwhile. Both are taken off again afterwards, so the
element is back exactly as it was. If the page changes the title while it is held, the new text is used.
-->
<script lang="ts">
    import { onMount } from 'svelte';

    const SHOW_DELAY = 350;
    const MARGIN = 8;
    const GAP = 8;

    let text = $state('');
    let visible = $state(false);
    let anchor: undefined | DOMRect = $state();
    let box: undefined | HTMLDivElement = $state();
    let w = $state(0);
    let h = $state(0);

    // what an element looked like before the tooltip touched it
    type Kept = { title: string; label: boolean; describedby: string | null };
    const kept = new WeakMap<Element, Kept>();
    let current: undefined | Element;
    let timer: undefined | ReturnType<typeof setTimeout>;
    let watchTimer: undefined | ReturnType<typeof setInterval>;
    const TIP_ID = 'title-tooltip';

    let pos = $derived.by(() => {
        if (!anchor) return { x: 0, y: 0, below: false };
        const below = anchor.top - h - GAP < MARGIN;
        const x = Math.min(Math.max(anchor.left + anchor.width / 2 - w / 2, MARGIN), Math.max(MARGIN, window.innerWidth - w - MARGIN));
        const y = below ? anchor.bottom + GAP : anchor.top - h - GAP;
        return { x, y, below };
    });

    // the page may change or remove the title while the element is held
    const watcher = typeof MutationObserver === 'undefined' ? undefined : new MutationObserver(() => {
        const el = current;
        if (!el) return;
        const now = el.getAttribute('title');
        const k = kept.get(el);
        if (now === null) {
            // the title was removed by the page: nothing to show any more
            if (k) k.title = '';
            hide();
        } else if (k) {
            k.title = now;
            el.removeAttribute('title');
            watcher?.takeRecords();
            text = now;
        }
    });

    function take(el: Element) {
        const title = el.getAttribute('title');
        if (!title) return;
        const label = !el.hasAttribute('aria-label') && !el.textContent?.trim();
        kept.set(el, { title, label, describedby: el.getAttribute('aria-describedby') });
        if (label) el.setAttribute('aria-label', title);
        el.removeAttribute('title');
        watcher?.observe(el, { attributes: true, attributeFilter: ['title'] });
    }

    function release(el: Element | undefined) {
        if (!el) return;
        watcher?.disconnect();
        const k = kept.get(el);
        if (!k) return;
        kept.delete(el);
        if (k.title && !el.hasAttribute('title')) el.setAttribute('title', k.title);
        if (k.label) el.removeAttribute('aria-label');
        if (k.describedby === null) el.removeAttribute('aria-describedby');
        else el.setAttribute('aria-describedby', k.describedby);
    }

    function hide() {
        clearTimeout(timer);
        clearInterval(watchTimer);
        visible = false;
        release(current);
        current = undefined;
    }

    function start(el: Element, delay: number) {
        if (el === current) return;
        hide();
        take(el);
        const k = kept.get(el);
        if (!k?.title) return;
        current = el;
        timer = setTimeout(
            () => {
                const t = kept.get(el)?.title;
                if (!t) return;
                text = t;
                anchor = el.getBoundingClientRect();
                const ids = [kept.get(el)?.describedby, TIP_ID].filter(Boolean).join(' ');
                el.setAttribute('aria-describedby', ids);
                visible = true;
                // an element that goes away under the pointer must not leave the tooltip behind
                watchTimer = setInterval(() => !el.isConnected && hide(), 300);
            },
            // moving from one element to the next one shows it at once
            delay,
        );
    }

    let shownAt = 0;
    $effect(() => {
        if (visible) shownAt = Date.now();
    });

    onMount(() => {
        const onOver = (e: PointerEvent) => {
            if (e.pointerType === 'touch') return;
            const target = e.target instanceof Element ? e.target : null;
            const el = target?.closest('[title]');
            if (el && el !== current) {
                start(el, visible || Date.now() - shownAt < 600 ? 0 : SHOW_DELAY);
            } else if (!el && current && !(target && current.contains(target))) {
                hide();
            }
        };
        const onOut = (e: PointerEvent) => {
            if (current && e.relatedTarget instanceof Node && current.contains(e.relatedTarget)) return;
            if (current && e.target instanceof Node && current.contains(e.target)) hide();
        };
        const onFocus = (e: FocusEvent) => {
            const el = e.target instanceof Element ? e.target.closest('[title]') : null;
            // only for the keyboard: a click must not leave a tooltip behind
            if (el && el.matches(':focus-visible')) start(el, 0);
        };
        const onKey = (e: KeyboardEvent) => e.key === 'Escape' && hide();

        document.addEventListener('pointerover', onOver);
        document.addEventListener('pointerout', onOut);
        document.addEventListener('pointerdown', hide);
        document.addEventListener('focusin', onFocus);
        document.addEventListener('focusout', hide);
        document.addEventListener('keydown', onKey);
        window.addEventListener('scroll', hide, true);
        window.addEventListener('blur', hide);
        return () => {
            hide();
            document.removeEventListener('pointerover', onOver);
            document.removeEventListener('pointerout', onOut);
            document.removeEventListener('pointerdown', hide);
            document.removeEventListener('focusin', onFocus);
            document.removeEventListener('focusout', hide);
            document.removeEventListener('keydown', onKey);
            window.removeEventListener('scroll', hide, true);
            window.removeEventListener('blur', hide);
        };
    });
</script>

<div
    bind:this={box}
    bind:offsetWidth={w}
    bind:offsetHeight={h}
    id="title-tooltip"
    role="tooltip"
    class="bg-foreground text-background pointer-events-none fixed top-0 left-0 z-[200] max-w-[min(20rem,calc(100vw-1rem))] rounded-md px-2.5 py-1.5 text-xs leading-snug font-medium shadow-lg transition-opacity duration-150 {visible ? 'opacity-100' : 'opacity-0'}"
    style:transform="translate({Math.round(pos.x)}px, {Math.round(pos.y)}px)"
    aria-hidden={!visible}
>
    {text}
</div>
