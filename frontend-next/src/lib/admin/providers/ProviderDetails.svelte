<script lang="ts">
    import { guard } from '$lib/unsaved.svelte';
    import type { ProviderResponse } from '$api/types/auth_provider.ts';
    import ProviderConfig from './ProviderConfig.svelte';
    import ProviderDelete from './ProviderDelete.svelte';
    import Tabs from '$lib5/tabs/Tabs.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import AuditHistory from '$lib5/admin/audit/AuditHistory.svelte';
    import { HISTORY_TAB } from '$lib5/admin/audit/system';

    let {
        provider = $bindable(),
        onSave = $bindable(),
    }: {
        provider: ProviderResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();

    const tabs = [ta.tabs.config, HISTORY_TAB];
    let selected = $state(tabs[0]);
</script>

<div class="ld-root flex flex-col gap-4">
    <div class="ld-top flex flex-wrap items-start gap-2">
        <div class="min-w-[16rem] flex-1">
            <Tabs {tabs} bind:selected={() => selected, tab => guard(() => (selected = tab))} />
        </div>
        <ProviderDelete {provider} bind:onSave />
    </div>

    <div class="ld-body">
    {#if selected === ta.tabs.config}
        <ProviderConfig bind:provider bind:onSave />
    {:else if selected === HISTORY_TAB}
        <AuditHistory targetId={provider.id} />
    {/if}
    </div>
</div>
