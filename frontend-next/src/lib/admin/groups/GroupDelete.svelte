<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';
    import type { GroupResponse } from '$api/types/groups.ts';

    let {
        group,
        onSave,
    }: {
        group: GroupResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.groups.delete1}
    name={group.name}
    disabledReason={undefined}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/groups/${group.id}`);
        return res.error?.message;
    }}
    onDone={onSave}
/>
