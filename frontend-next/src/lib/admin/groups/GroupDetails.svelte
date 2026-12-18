<script lang="ts">
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import Tabs from '$lib5/tabs/Tabs.svelte';
    import type { GroupResponse } from '$api/types/groups.ts';
    import GroupConfig from '$lib5/admin/groups/GroupConfig.svelte';
    import GroupDelete from '$lib5/admin/groups/GroupDelete.svelte';
    import GroupUsers from '$lib5/admin/groups/GroupUsers.svelte';

    let {
        group,
        groups,
        onSave,
    }: {
        group: GroupResponse;
        groups: GroupResponse[];
        onSave: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    const tabs = [ta.nav.config, ta.nav.users];
    let selected = $state(tabs[0]);

    let focusFirst: undefined | (() => void) = $state();

    $effect(() => {
        if (group.id) {
            requestAnimationFrame(() => {
                focusFirst?.();
            });
        }
    });
</script>

<div class="ld-top flex flex-wrap items-start gap-2">
    <div class="min-w-[16rem] flex-1">
        <Tabs {tabs} bind:selected bind:focusFirst />
    </div>
    <GroupDelete {group} {onSave} />
</div>

<div class="ld-body">
    {#if selected === ta.nav.config}
        <GroupConfig {group} {groups} {onSave} />
    {:else if selected === ta.nav.users}
        <GroupUsers {group} />
    {/if}
</div>
