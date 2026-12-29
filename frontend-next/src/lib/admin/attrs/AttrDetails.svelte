<script lang="ts">
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import EntityHeader from '$lib5/EntityHeader.svelte';
    import { Braces } from '@lucide/svelte';
    import type { UserAttrConfigValueResponse } from '$api/types/user_attrs.ts';
    import AttrConfig from '$lib5/admin/attrs/AttrConfig.svelte';
    import AttrDelete from '$lib5/admin/attrs/AttrDelete.svelte';

    let {
        attr,
        attrs,
        onSave,
    }: {
        attr: UserAttrConfigValueResponse;
        attrs: UserAttrConfigValueResponse[];
        onSave: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();
</script>

<div class="ld-top">
    <EntityHeader title={attr.name} subtitle={attr.desc || undefined} icon={Braces}>
        {#snippet actions()}
            <AttrDelete {attr} {onSave} />
        {/snippet}
    </EntityHeader>
</div>

<div class="ld-body">
    <AttrConfig {attr} {attrs} {onSave} />
</div>
