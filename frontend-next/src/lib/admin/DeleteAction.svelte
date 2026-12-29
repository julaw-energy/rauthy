<script lang="ts">
    // A "Delete" action for the header of a details pane: a button that opens a confirmation. It replaces the
    // former "Delete" tabs. `run` returns an error message, or nothing when it worked.
    import type { Snippet } from 'svelte';
    import { Trash2 } from '@lucide/svelte';
    import EntityName from '$lib5/EntityName.svelte';
    import Modal from '$lib5/Modal.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';

    let {
        title,
        name,
        message,
        disabledReason,
        confirmDisabled = false,
        run,
        onDone,
        children,
    }: {
        /** the question or warning of the confirmation, and the label for screen readers */
        title: string;
        /** what is being deleted, shown in bold below the text (a name or an id) */
        name?: string;
        message?: string;
        /** set when this entry cannot be deleted: the button is shown disabled with this as its tooltip */
        disabledReason?: string;
        /** keeps the confirm button disabled, e.g. until an extra checkbox is ticked */
        confirmDisabled?: boolean;
        run: () => Promise<string | undefined | void>;
        onDone: () => void;
        /** extra content between the message and the buttons */
        children?: Snippet;
    } = $props();

    let t = useI18n();

    let showModal = $state(false);
    let err = $state('');
    let busy = $state(false);

    async function onSubmit() {
        err = '';
        busy = true;
        let e = await run();
        busy = false;
        if (e) {
            err = e;
        } else {
            showModal = false;
            onDone();
        }
    }
</script>

{#if disabledReason}
    <span title={disabledReason}>
        <Button level={-3} isDisabled onclick={() => {}}>
            <span class="flex items-center gap-1.5"><Trash2 class="size-4" />{t.common.delete}</span>
        </Button>
    </span>
{:else}
    <Button level={-3} onclick={() => ((err = ''), (showModal = true))}>
        <span class="flex items-center gap-1.5"><Trash2 class="size-4" />{t.common.delete}</span>
    </Button>
{/if}

<Modal bind:showModal ariaLabel={title} class="max-w-[calc(100vw-3rem)] sm:max-w-md">
    <h3 class="pr-6 text-base leading-snug font-semibold sm:text-lg">{t.common.delete}</h3>
    <p class="text-sm">{title}</p>
    {#if name}
        <EntityName {name} />
    {/if}
    {#if message}
        <p class="text-muted-foreground text-sm">{message}</p>
    {/if}
    {@render children?.()}
    <ErrorAlert {err} />
    <div class="flex justify-end gap-2">
        <Button level={3} onclick={() => (showModal = false)}>{t.common.cancel}</Button>
        <Button level={-1} isLoading={busy} isDisabled={confirmDisabled} onclick={onSubmit}>{t.common.delete}</Button>
    </div>
</Modal>
