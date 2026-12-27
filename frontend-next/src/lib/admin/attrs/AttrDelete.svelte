<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';
    import type { UserAttrConfigValueResponse } from '$api/types/user_attrs.ts';

    let {
        attr,
        onSave,
    }: {
        attr: UserAttrConfigValueResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.attrs.delete1}
    name={attr.name}
    disabledReason={undefined}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/users/attr/${attr.name}`);
        return res.error?.message;
    }}
    onDone={onSave}
/>
