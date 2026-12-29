<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';
    import type { ClientResponse } from '$api/types/clients.ts';

    let {
        client,
        onSave,
    }: {
        client: ClientResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.clients.delete1}
    name={client.name || client.id}
    deletable={client.id !== 'rauthy'}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/clients/${client.id}`);
        return res.error?.message;
    }}
    onDone={onSave}
/>
