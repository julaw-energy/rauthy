<script lang="ts">
    import { guard } from '$lib/unsaved.svelte';
    import ApiKeyConfig from './ApiKeyConfig.svelte';
    import ApiKeySecret from './ApiKeySecret.svelte';
    import EntityHeader from '$lib5/EntityHeader.svelte';
    import { KeyRound } from '@lucide/svelte';
    import Tabs from '$lib5/tabs/Tabs.svelte';
    import type { ApiKeyResponse } from '$api/types/api_keys.ts';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import ApiKeyDelete from '$lib5/admin/api_keys/ApiKeyDelete.svelte';
    import AuditHistory from '$lib5/admin/audit/AuditHistory.svelte';
    import { HISTORY_TAB } from '$lib5/admin/audit/system';

    let {
        key = $bindable(),
        onSave = $bindable(),
    }: {
        key: ApiKeyResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();

    const tabs = [ta.tabs.config, 'Secret', HISTORY_TAB];
    let selected = $state(tabs[0]);
    let focusFirst: undefined | (() => void) = $state();

    $effect(() => {
        if (key.name) {
            focusFirst?.();
        }
    });
</script>

<div class="ld-root flex flex-col gap-4">
    <div class="ld-top">
        <EntityHeader title={key.name} icon={KeyRound}>
            {#snippet actions()}
                <ApiKeyDelete {key} {onSave} />
            {/snippet}
        </EntityHeader>
        <Tabs {tabs} bind:selected={() => selected, tab => guard(() => (selected = tab))} bind:focusFirst />
    </div>

    <div class="ld-body">
    {#if selected === ta.tabs.config}
        <ApiKeyConfig bind:key {onSave} />
    {:else if selected === 'Secret'}
        <ApiKeySecret {key} />
    {:else if selected === HISTORY_TAB}
        <AuditHistory targetId={key.name} />
    {/if}
    </div>
</div>
