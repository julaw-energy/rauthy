<script lang="ts">
    import { onDestroy } from 'svelte';
    import type { Snippet } from 'svelte';
    import IconCheck from '$icons/IconCheck.svelte';
    import IconClipboard from '$icons/IconClipboard.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';

    // A copy button that confirms in place: the clipboard icon turns into a green check for a moment
    // and its title reads "Copied!".
    let {
        value,
        ariaLabel,
        children,
    }: {
        // a getter is allowed for values that are computed only when copying
        value: string | (() => string);
        ariaLabel?: string;
        // custom content instead of the clipboard icon, e.g. a monospace value
        children?: Snippet;
    } = $props();

    let t = useI18n();

    let copied = $state(false);
    let failed = $state(false);
    let timer: ReturnType<typeof setTimeout> | undefined;

    async function copy() {
        const v = typeof value === 'function' ? value() : value;
        try {
            await navigator.clipboard.writeText(v);
            failed = false;
        } catch {
            failed = true;
        }
        copied = true;
        clearTimeout(timer);
        timer = setTimeout(() => (copied = false), 2000);
    }

    onDestroy(() => clearTimeout(timer));
</script>

<span class="relative inline-flex items-center">
    <Button ariaLabel={ariaLabel ?? t.common.copyToClip} invisible onclick={copy}>
        <span title={copied ? (failed ? 'Copy blocked' : 'Copied!') : t.common.copyToClip} class="inline-flex items-center">
            {#if children}
                {#if copied && !failed}
                    <span class="mr-1 text-emerald-600 dark:text-emerald-400"><IconCheck width="0.9rem" opacity={1} /></span>
                {/if}
                {@render children()}
            {:else if copied && !failed}
                <span class="text-emerald-600 dark:text-emerald-400"><IconCheck width="1.1rem" opacity={1} /></span>
            {:else}
                <IconClipboard width="1.1rem" />
            {/if}
        </span>
    </Button>
</span>
