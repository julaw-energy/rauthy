<script lang="ts">
    import EntityName from '$lib5/EntityName.svelte';
    import Modal from '$lib5/Modal.svelte';
    import { Trash2 } from '@lucide/svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { fetchDelete } from '$api/fetch';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useSession } from '$state/session.svelte';

    let {
        userId,
        email,
        onSave,
        onDeleted,
    }: {
        userId: string;
        email: string;
        onSave: () => void;
        // called after the user is gone, e.g. to close the details panel
        onDeleted?: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();
    let session = useSession('admin');

    let err = $state('');

    async function onSubmit() {
        err = '';

        let res = await fetchDelete(`/auth/v1/users/${userId}`);
        if (res.error) {
            err = res.error.message;
        } else {
            onSave();
            onDeleted?.();
        }
    }

    let showModal = $state(false);
</script>

{#if session.get()?.user_id === userId}
    <span title={`${ta.users.antiLockout.rule}: ${ta.users.antiLockout.delete}`}>
        <Button level={-3} isDisabled onclick={() => {}}>
            <span class="flex items-center gap-1.5"><Trash2 class="size-4" />{t.common.delete}</span>
        </Button>
    </span>
{:else}
    <Button level={-3} onclick={() => ((err = ''), (showModal = true))}>
        <span class="flex items-center gap-1.5"><Trash2 class="size-4" />{t.common.delete}</span>
    </Button>
{/if}

<Modal bind:showModal ariaLabel={ta.users.deleteUser}>
    <h3 class="text-lg font-semibold">{ta.users.deleteUser}</h3>
    <EntityName name={email} mono />
    <ErrorAlert {err} />
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (showModal = false)}>{t.common.cancel}</Button>
        <Button level={-1} onclick={onSubmit}>{t.common.delete}</Button>
    </div>
</Modal>
