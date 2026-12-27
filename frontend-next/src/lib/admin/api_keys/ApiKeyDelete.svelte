<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';
    import type { ApiKeyResponse } from '$api/types/api_keys.ts';

    let {
        key,
        onSave,
    }: {
        key: ApiKeyResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.api_key.delete1}
    name={key.name}
    disabledReason={undefined}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/api_keys/${key.name}`);
        return res.error?.message;
    }}
    onDone={onSave}
/>
