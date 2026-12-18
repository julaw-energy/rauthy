<script lang="ts">
    import { guard } from '$lib/unsaved.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import Tabs from '$lib5/tabs/Tabs.svelte';
    import type { ClientResponse } from '$api/types/clients.ts';
    import ClientConfig from '$lib5/admin/clients/ClientConfig.svelte';
    import ClientSecret from '$lib5/admin/clients/ClientSecret.svelte';
    import ClientDelete from '$lib5/admin/clients/ClientDelete.svelte';
    import ClientBranding from '$lib5/admin/clients/branding/ClientBranding.svelte';
    import { useTrigger } from '$lib/state/callback.svelte';
    import AuditHistory from '$lib5/admin/audit/AuditHistory.svelte';
    import { HISTORY_TAB } from '$lib5/admin/audit/system';

    let {
        client,
        clients,
        scopesAll,
        onSave,
    }: {
        client: ClientResponse;
        clients: ClientResponse[];
        scopesAll: string[];
        onSave: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    const tabs = [ta.nav.config, 'Secret', 'Branding', HISTORY_TAB];
    let selected = $state(tabs[0]);

    let focusFirst: undefined | (() => void) = $state();

    // the client object is replaced after every save, only a different client moves the focus
    const clientId = $derived(client.id);

    $effect(() => {
        if (clientId) {
            requestAnimationFrame(() => {
                focusFirst?.();
            });
        }
    });
</script>

<div class="ld-top flex flex-wrap items-start gap-2">
    <div class="min-w-[16rem] flex-1">
        <Tabs {tabs} bind:selected={() => selected, tab => guard(() => (selected = tab))} bind:focusFirst />
    </div>
    <ClientDelete {client} {onSave} />
</div>

<div class="ld-body">
    {#if selected === ta.nav.config}
        <ClientConfig {client} {clients} {scopesAll} {onSave} />
    {:else if selected === 'Secret'}
        <ClientSecret {client} />
    {:else if selected === 'Branding'}
        <ClientBranding {client} />
    {:else if selected === HISTORY_TAB}
        <AuditHistory targetId={client.id} />
    {/if}
</div>
