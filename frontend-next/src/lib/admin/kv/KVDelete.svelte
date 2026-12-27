<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import type { IParam } from '$state/param.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete } from '$api/fetch';

    let {
        ns,
        onDelete,
    }: {
        ns: IParam;
        onDelete: () => void;
    } = $props();

    let ta = useI18nAdmin();
</script>

<DeleteAction
    title={ta.kv.delNsMsg}
    name={ns.get()}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/kv/ns/${ns.get()}`);
        return res.error?.message;
    }}
    onDone={onDelete}
/>
