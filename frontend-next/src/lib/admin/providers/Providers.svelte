<script lang="ts">
    import { Cloud } from '@lucide/svelte';
    import ListDetails from '$lib/ListDetails.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import { onMount } from 'svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchPost } from '$api/fetch';
    import { useParam } from '$state/param.svelte';
    import { useTrigger } from '$lib/state/callback.svelte';
    import type { ProviderResponse } from '$api/types/auth_provider.ts';
    import DataTable from '$lib/components/data-table/data-table.svelte';
    import { boolCol, textCol } from '$lib/components/data-table/columns';
    import type { FeaturedColumnDef } from '$lib/components/data-table/data-table-features';
    import { toast } from 'svelte-sonner';
    import ButtonAddModal from '$lib5/button/ButtonAddModal.svelte';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import DetailsSheet from '$lib5/DetailsSheet.svelte';
    import ProviderAddNew from '$lib5/admin/providers/ProviderAddNew.svelte';
    import ProviderDetails from '$lib5/admin/providers/ProviderDetails.svelte';

    let ta = useI18nAdmin();

    let refAddNew: undefined | HTMLButtonElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => refAddNew?.focus());

    let closeModal: undefined | (() => void) = $state();

    let pid = useParam('pid');
    let err = $state('');
    let providers: ProviderResponse[] = $state([]);
    let provider: undefined | ProviderResponse = $derived(providers.find(p => p.id === pid.get()));

    const columns: FeaturedColumnDef<ProviderResponse>[] = [
        textCol<ProviderResponse>('name', ta.common.name, { size: 220 }),
        textCol<ProviderResponse>('typ', 'Type', { size: 140 }),
        textCol<ProviderResponse>('issuer', 'Issuer', { size: 320 }),
        boolCol<ProviderResponse>('enabled', ta.common.enabled),
        boolCol<ProviderResponse>('auto_onboarding', 'Auto-Onboarding', { size: 160 }),
        boolCol<ProviderResponse>('auto_link', ta.providers.config.autoLink, { size: 140 }),
        boolCol<ProviderResponse>('use_pkce', 'PKCE', { size: 90 }),
    ];

    onMount(() => {
        fetchData();
    });

    async function fetchData() {
        let res = await fetchPost<ProviderResponse[]>('/auth/v1/providers');
        if (res.body) {
            providers = res.body;
        } else {
            err = res.error?.message || 'Error';
        }
    }

    function onSave(another?: boolean) {
        if (another) {
            // modal stays open; the add form already reset itself back to the first step
            toast.success('Saved');
        } else {
            pid.set(undefined);
            closeModal?.();
        }
        fetchData();
    }
</script>

    {#snippet addEntry()}
                    <ButtonAddModal bind:ref={refAddNew} level={providers.length === 0 ? 1 : 2} bind:closeModal fullHeight>
                        <ProviderAddNew {onSave} />
                    </ButtonAddModal>
    {/snippet}

<ContentAdmin>

    {#if err}
        <ErrorAlert {err} />
    {/if}

    <div id="federation" class="min-h-0" aria-label={ta.common.details}>
        <ListDetails
            id="providers"
            items={providers.map(p => ({
                id: p.id,
                title: p.name,
                subtitle: p.issuer,
                image: `/auth/v1/providers/${p.id}/img`,
                badge: p.enabled ? undefined : 'disabled',
                muted: !p.enabled,
                sort: { [ta.common.name]: p.name, Issuer: p.issuer },
            }))}
            selected={provider?.id}
            onSelect={id => pid.set(id)}
            title={provider?.name ?? ''}
            header={false}
            actions={addEntry}
        >
            {#snippet table(viewSwitch)}
        <DataTable
            leading={viewSwitch}
            data={providers}
            {columns}
            clientSide
            searchable
            getRowId={p => p.id}
            onRowClick={p => pid.set(p.id)}
            onFetch={fetchData}
            emptyState
            emptyIcon={Cloud}
            emptyTitle="No providers"
            emptyDescription="Providers let users sign in with an account they already have elsewhere, such as Google or GitHub. Add the first one to get started."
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
    {#if provider}
        {#key provider.id}
            <ProviderDetails bind:provider onSave={fetchData} />
        {/key}
    {/if}
            {/snippet}
        </ListDetails>
    </div>
</ContentAdmin>
