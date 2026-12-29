<script lang="ts">
    import ScopeConfig from './ScopeConfig.svelte';
    import ScopeDelete from './ScopeDelete.svelte';
    import type { UserAttrConfigValueResponse } from '$api/types/user_attrs.ts';
    import type { ScopeResponse } from '$api/types/scopes.ts';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import EntityHeader from '$lib5/EntityHeader.svelte';
    import { Tag } from '@lucide/svelte';

    let {
        attrs,
        scope,
        scopes,
        onSave,
    }: {
        attrs: UserAttrConfigValueResponse[];
        scope: ScopeResponse;
        scopes: ScopeResponse[];
        onSave: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();
</script>

<div class="ld-top">
    <EntityHeader title={scope.name} icon={Tag}>
        {#snippet actions()}
            <ScopeDelete {scope} {onSave} />
        {/snippet}
    </EntityHeader>
</div>

<div class="ld-body">
    <ScopeConfig {attrs} {scope} {scopes} {onSave} />
</div>
