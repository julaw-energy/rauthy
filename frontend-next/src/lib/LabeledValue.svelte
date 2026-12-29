<script lang="ts">
    import CopyButton from '$lib/CopyButton.svelte';
    import type { Snippet } from 'svelte';
    import IconClipboard from '$icons/IconClipboard.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import Tooltip from '$lib5/Tooltip.svelte';

    let {
        label,
        title,
        mono,
        copyToClip,
        button,
        children,
    }: {
        label?: string;
        title?: string;
        mono?: boolean;
        copyToClip?: string;
        button?: Snippet;
        children: Snippet;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    let text = $state(t.common.copyToClip);

    function copy(value: string) {
        navigator.clipboard.writeText(value);
        text = ta.common.copiedToClip;
        setTimeout(() => {
            text = t.common.copyToClip;
        }, 3000);
    }
</script>

<div class="flex min-w-0 flex-col gap-1">
    {#if label}
        <div class="text-muted-foreground text-xs font-medium tracking-wide">{label}</div>
    {/if}
    <!-- like upstream: the value is plain text under its label, not a disabled-looking input; the copy button sits next to it -->
    <div class="flex min-w-0 items-center gap-1">
        <div
            title={title || label || ''}
            class="text-foreground min-w-0 py-0.5 text-sm font-medium [overflow-wrap:anywhere] {mono ? 'font-mono' : ''}"
        >
            {@render children()}
        </div>
        {#if button}
            {@render button()}
        {/if}
        {#if copyToClip}
            <CopyButton value={copyToClip} />
        {/if}
    </div>
</div>
