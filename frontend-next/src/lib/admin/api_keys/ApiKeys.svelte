<script lang="ts">
    import ListDetails from '$lib/ListDetails.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import { onMount } from 'svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { KeyRound } from '@lucide/svelte';
    import { fetchDelete, fetchGet } from '$api/fetch';
    import type { RowDeletion } from '$lib/components/data-table/row-deletion';
    import { useParam } from '$state/param.svelte';
    import { useTrigger } from '$lib/state/callback.svelte';
    import type { ApiKeyResponse, ApiKeysResponse } from '$api/types/api_keys.ts';
    import DataTable from '$lib/components/data-table/data-table.svelte';
    import { dateCol, fnTextCol, textCol } from '$lib/components/data-table/columns';
    import type { FeaturedColumnDef } from '$lib/components/data-table/data-table-features';
    import { toast } from 'svelte-sonner';
    import ButtonAddModal from '$lib5/button/ButtonAddModal.svelte';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import DetailsSheet from '$lib5/DetailsSheet.svelte';
    import ApiKeyAddNew from '$lib5/admin/api_keys/ApiKeyAddNew.svelte';
    import ApiKeyDetails from '$lib5/admin/api_keys/ApiKeyDetails.svelte';

    let ta = useI18nAdmin();

    function expiry(ts?: number) {
        if (!ts) return 'Never expires';
        const days = Math.floor((ts * 1000 - Date.now()) / 86_400_000);
        if (days < 0) return 'Expired';
        if (days === 0) return 'Expires today';
        return `Expires in ${days} day${days === 1 ? '' : 's'}`;
    }

    let refAddNew: undefined | HTMLButtonElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => refAddNew?.focus());

    let closeModal: undefined | (() => void) = $state();
    // bumped by "save & add another" to remount the add form empty
    let addNonce = $state(0);

    let err = $state('');
    let keys: ApiKeyResponse[] = $state([]);
    let kid = useParam('kn');
    let key: undefined | ApiKeyResponse = $derived(keys.find(k => k.name === kid.get()));

    const columns: FeaturedColumnDef<ApiKeyResponse>[] = [
        textCol<ApiKeyResponse>('name', ta.api_key.keyName, { size: 260 }),
        dateCol<ApiKeyResponse>('created', 'Created'),
        dateCol<ApiKeyResponse>('expires', ta.api_key.expires),
        fnTextCol<ApiKeyResponse>('access', 'Access', k => (k.access ?? []).map(a => a.group).join(', '), { size: 360 }),
    ];

    const remove: RowDeletion<ApiKeyResponse> = {
        label: x => x.name,
        canRemove: x => true,
        run: async x => {
            let res = await fetchDelete(`/auth/v1/api_keys/${x.name}`);
            if (res.error) throw new Error(res.error.message);
        },
        onDeleted: fetchApiKeys,
    };

    onMount(() => {
        fetchApiKeys();
    });

    async function fetchApiKeys() {
        let res = await fetchGet<ApiKeysResponse>('/auth/v1/api_keys');
        if (res.body) {
            keys = res.body.keys;
        } else {
            err = res.error?.message || 'Error';
        }
    }

    function onNewKey(another?: boolean) {
        if (another) {
            addNonce++;
            toast.success('Saved');
        } else {
            closeModal?.();
        }
        fetchApiKeys();
    }
</script>

    {#snippet addEntry()}
                    <ButtonAddModal bind:ref={refAddNew} level={keys.length === 0 ? 1 : 2} bind:closeModal alignRight>
                        {#key addNonce}
                            <ApiKeyAddNew {keys} onSave={onNewKey} />
                        {/key}
                    </ButtonAddModal>
    {/snippet}

<ContentAdmin>

    {#if err}
        <ErrorAlert {err} />
    {/if}

    <div id="keys" class="min-h-0" aria-label={ta.common.details}>
        <ListDetails
            id="api_keys"
            items={keys.map(k => ({
                id: k.name,
                title: k.name,
                subtitle: expiry(k.expires),
                icon: KeyRound,
                badge: k.expires && k.expires * 1000 < Date.now() ? 'expired' : undefined,
                muted: !!k.expires && k.expires * 1000 < Date.now(),
                // a key that never expires comes last when sorted by expiry
                sort: { [ta.common.name]: k.name, [ta.api_key.expires]: k.expires ?? Number.MAX_SAFE_INTEGER, Created: k.created },
            }))}
            selected={key?.name}
            onSelect={id => kid.set(id)}
            title={key?.name ?? ''}
            header={false}
            actions={addEntry}
        >
            {#snippet table(viewSwitch)}
        <DataTable
            leading={viewSwitch}
            data={keys}
            {columns}
            clientSide
            searchable
            getRowId={k => k.name}
            {remove}
            onRowClick={k => kid.set(k.name)}
            onFetch={fetchApiKeys}
            emptyState
            emptyIcon={KeyRound}
            emptyTitle="No API keys"
            emptyDescription="API keys give scripts and services limited access to the Rauthy API. Create one to get started."
            emptyAction={addEntry}
        >
            {#snippet toolbar()}
                <div class="ml-auto flex items-center gap-2">
                    {@render addEntry()}
                </div>
            {/snippet}
        </DataTable>
            {/snippet}
            {#snippet detail()}
    {#if key}
        {#key key.name}
            <ApiKeyDetails bind:key onSave={fetchApiKeys} />
        {/key}
    {/if}
            {/snippet}
        </ListDetails>
    </div>
</ContentAdmin>
