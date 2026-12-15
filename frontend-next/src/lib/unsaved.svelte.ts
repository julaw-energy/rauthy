import { untrack } from 'svelte';

/**
 * Guards forms with unsaved changes. A form registers with `trackUnsaved`, whatever would unmount
 * it goes through `guard`, and `<UnsavedDialog>` asks before the changes are thrown away.
 */
const dirty = new Set<symbol>();

export const pending: { run?: () => void } = $state({});

export const hasUnsaved = () => dirty.size > 0;

export function trackUnsaved(isDirty: () => boolean) {
    const key = Symbol();
    $effect(() => {
        if (isDirty()) dirty.add(key);
        else dirty.delete(key);
        return () => void dirty.delete(key);
    });
}

export function guard(run: () => void) {
    if (hasUnsaved()) pending.run = run;
    else run();
}

export function discard() {
    const run = pending.run;
    dirty.clear();
    pending.run = undefined;
    run?.();
}

/**
 * For a form with many fields: its values are remembered at the first click or key press inside it,
 * so what loads late is not taken for an edit. Put `{@attach edits.watch}` around the form and call
 * `edits.reset()` after a successful save.
 */
export function editGuard(snapshot: () => unknown) {
    let base: string | undefined = $state();
    const now = () => JSON.stringify(snapshot());
    let dirty = $derived(base !== undefined && now() !== base);
    trackUnsaved(() => dirty);

    const touch = () => (base ??= untrack(now));

    return {
        watch(node: HTMLElement) {
            const events = ['pointerdown', 'keydown', 'paste'];
            events.forEach(e => node.addEventListener(e, touch, true));
            return () => events.forEach(e => node.removeEventListener(e, touch, true));
        },
        reset: () => (base = undefined),
        get dirty() {
            return dirty;
        },
    };
}

/**
 * For a form that compares its fields with the saved values itself: counts as edited only after the
 * user clicked, typed or pasted inside it. A field that is filled or reformatted by the form
 * (loading, defaults, a phone number normalised by its input) is then never taken for an edit.
 * Put `{@attach touch.watch}` around the form and call `touch.reset()` after a successful save.
 */
export function touchGuard() {
    let touched = $state(false);
    return {
        watch(node: HTMLElement) {
            const on = () => (touched = true);
            const events = ['pointerdown', 'keydown', 'paste'];
            events.forEach(e => node.addEventListener(e, on, true));
            return () => events.forEach(e => node.removeEventListener(e, on, true));
        },
        reset: () => (touched = false),
        get touched() {
            return touched;
        },
    };
}
