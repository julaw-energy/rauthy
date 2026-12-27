<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';
    import type { RoleResponse } from '$api/types/roles.ts';

    let {
        role,
        onSave,
    }: {
        role: RoleResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.roles.delete1}
    name={role.name}
    disabledReason={role.name === 'rauthy_admin' ? ta.roles.adminNoMod.replace(/<[^>]*>/g, '') : undefined}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/roles/${role.id}`);
        return res.error?.message;
    }}
    onDone={onSave}
/>
