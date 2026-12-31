<script lang="ts">
    import { tx } from '$lib/text';
    import type { PamGroupHostsCountResponse, PamGroupResponse } from '$api/types/pam';
    import EntityHeader from '$lib5/EntityHeader.svelte';
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import LabeledValue from '$lib/LabeledValue.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import IconInfo from '$icons/IconInfo.svelte';
    import { slide } from 'svelte/transition';
    import Button from '$lib/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { fetchDelete, fetchGet } from '$api/fetch';

    let {
        group,
        onDelete,
    }: {
        group: PamGroupResponse;
        onDelete: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    let showInfo = $state(false);
    let hostsCount = $state(0);
    let canBeDeleted = $derived(
        group.typ === 'generic' ||
            group.typ === 'local' ||
            (group.typ === 'host' && hostsCount === 0),
    );

    $effect(() => {
        fetchHostsCount();
    });

    async function fetchHostsCount() {
        if (group.typ !== 'host') {
            hostsCount = 0;
            return;
        }

        let url = `/auth/v1/pam/groups/${group.id}/hosts_count`;
        let res = await fetchGet<PamGroupHostsCountResponse>(url);
        if (res.body) {
            hostsCount = res.body.count;
        } else {
            console.error(res.error);
        }
    }
</script>

<div class="ld-top">
    <EntityHeader title={group.name} subtitle={group.typ} round>
        {#snippet actions()}
            <DeleteAction
                title={ta.groups.delete1}
                name={group.name}
                deletable={canBeDeleted}
                run={async () => {
                    let res = await fetchDelete(`/auth/v1/pam/groups/${group.id}`);
                    return res.error?.message;
                }}
                onDone={onDelete}
            />
        {/snippet}
    </EntityHeader>
</div>

<div class="grid max-w-xl gap-4">
    <LabeledValue label="ID">
        {group.id}
    </LabeledValue>
    <LabeledValue label={ta.pam.groupName}>
        {group.name}
    </LabeledValue>
    <LabeledValue label={ta.pam.groupType}>
        {group.typ}
        {#snippet button()}
            <Button invisible onclick={() => (showInfo = !showInfo)} ariaLabel="info">
                <IconInfo width="1.25rem" />
            </Button>
        {/snippet}
    </LabeledValue>

    {#if group.typ === 'host'}
        <LabeledValue label={tx('hosts')}>{hostsCount}</LabeledValue>
    {/if}

    {#if showInfo}
        <p class="text-muted-foreground bg-muted/40 rounded-xl border p-3 text-sm" transition:slide={{ duration: 150 }}>
            {#if group.name === 'wheel-rauthy'}
                {ta.pam.groupDescWheel}
            {:else if group.typ === 'host'}
                {ta.pam.groupDescHost}
            {:else if group.typ === 'generic'}
                {ta.pam.groupDescGeneric}
            {:else if group.typ === 'local'}
                {ta.pam.groupDescLocal}
            {:else if group.typ === 'user'}
                {ta.pam.groupDescUser}
            {/if}
        </p>
    {/if}

</div>
