<script lang="ts">
    // A confirmation for actions that are hard to undo (import over live settings, rotating keys, logging
    // everybody out, ...). The page keeps the `open` flag, the button only sets it; `onConfirm` runs the
    // original action once the user agrees. The warning box is amber, the confirm button red.
    import { TriangleAlert } from '@lucide/svelte';
    import Modal from '$lib5/Modal.svelte';
    import Button from '$lib5/button/Button.svelte';
    import EntityName from '$lib5/EntityName.svelte';
    import { useI18n } from '$state/i18n.svelte';

    let {
        open = $bindable(false),
        title,
        warning,
        name,
        confirmLabel,
        onConfirm,
    }: {
        open?: boolean;
        title: string;
        /** what can go wrong, in plain words */
        warning: string;
        /** what the action is applied to, shown in the highlighted box */
        name?: string;
        confirmLabel: string;
        onConfirm: () => void | Promise<void>;
    } = $props();

    let t = useI18n();
    let busy = $state(false);

    async function confirm() {
        busy = true;
        try {
            await onConfirm();
        } finally {
            busy = false;
            open = false;
        }
    }
</script>

<Modal bind:showModal={open} ariaLabel={title} class="max-w-[calc(100vw-3rem)] sm:max-w-md">
    <h3 class="pr-6 text-base leading-snug font-semibold sm:text-lg">{title}</h3>
    {#if name}
        <EntityName {name} />
    {/if}
    <p class="flex items-start gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
        <TriangleAlert class="mt-0.5 size-4 shrink-0 text-amber-500" />
        <span>{warning}</span>
    </p>
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (open = false)}>{t.common.cancel}</Button>
        <Button level={-1} isLoading={busy} onclick={confirm}>{confirmLabel}</Button>
    </div>
</Modal>
