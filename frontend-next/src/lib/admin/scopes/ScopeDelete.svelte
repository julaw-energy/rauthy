<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';
    import type { ScopeResponse } from '$api/types/scopes.ts';
    import { isDefaultScope } from '$utils/helpers';

    let {
        scope,
        onSave,
    }: {
        scope: ScopeResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.scopes.delete1}
    name={scope.name}
    disabledReason={isDefaultScope(scope.name) ? ta.scopes.deleteDefault : undefined}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/scopes/${scope.id}`);
        return res.error?.message;
    }}
    onDone={onSave}
/>
