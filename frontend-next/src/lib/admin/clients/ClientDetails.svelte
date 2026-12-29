<script lang="ts">
    import { guard } from '$lib/unsaved.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import Tabs from '$lib5/tabs/Tabs.svelte';
    import type { ClientResponse } from '$api/types/clients.ts';
    import ClientConfig from '$lib5/admin/clients/ClientConfig.svelte';
    import ClientDelete from '$lib5/admin/clients/ClientDelete.svelte';
    import ClientBranding from '$lib5/admin/clients/branding/ClientBranding.svelte';
    import { useTrigger } from '$lib/state/callback.svelte';
    import AuditHistory from '$lib5/admin/audit/AuditHistory.svelte';
    import { HISTORY_TAB } from '$lib5/admin/audit/system';
    import EntryAvatar from '$lib/EntryAvatar.svelte';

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

    const CONFIG_TABS = [
        ta.clients.settings.general,
        t.authorize.login,
        ta.clients.settings.tokens,
        ta.clients.settings.integrations,
    ];
    const TAB_BRANDING = ta.clients.branding.title;
    const tabs = [...CONFIG_TABS, TAB_BRANDING, HISTORY_TAB];
    let selected = $state(tabs[0]);
    // the config tabs share one form, so the form stays mounted while one of them is open
    let section = $derived(CONFIG_TABS.indexOf(selected));

    // the config tabs are panels of one form: moving between them loses nothing, only leaving the form asks
    function pick(tab: string) {
        if (CONFIG_TABS.includes(selected) && CONFIG_TABS.includes(tab)) {
            selected = tab;
        } else {
            guard(() => (selected = tab));
        }
    }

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

<div class="ld-top">
    <div class="mb-4 flex flex-wrap items-center gap-4">
        <EntryAvatar
            name={client.name || client.id}
            image={`/auth/v1/clients/${encodeURIComponent(client.id)}/logo?fallback=false`}
        />
        <div class="min-w-0 flex-1">
            <h2 class="truncate text-xl font-semibold">{client.name || client.id}</h2>
            <p class="text-muted-foreground truncate text-sm">
                {[client.name ? client.id : '', client.confidential ? ta.clients.confidential : 'Public']
                    .filter(Boolean)
                    .join(' · ')}
            </p>
        </div>
        <ClientDelete {client} {onSave} />
    </div>
    <Tabs {tabs} wrap bind:selected={() => selected, pick} bind:focusFirst />
</div>

<div class="ld-body">
    {#if section >= 0}
        <ClientConfig
            {client}
            {clients}
            {scopesAll}
            {onSave}
            bind:section={() => section, v => (selected = CONFIG_TABS[v])}
        />
    {:else if selected === TAB_BRANDING}
        <ClientBranding {client} />
    {:else if selected === HISTORY_TAB}
        <AuditHistory targetId={client.id} />
    {/if}
</div>
