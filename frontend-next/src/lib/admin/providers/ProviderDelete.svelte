<script lang="ts">
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import { onMount } from 'svelte';
    import type { ProviderLinkedUserResponse, ProviderResponse } from '$api/types/auth_provider.ts';
    import { fetchDelete, fetchGet } from '$api/fetch';
    import InputCheckbox from '$lib5/form/InputCheckbox.svelte';
    import Expandable from '$lib5/Expandable.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';

    let {
        provider,
        onSave = $bindable(),
    }: {
        provider: ProviderResponse;
        onSave: () => void;
    } = $props();

    let ta = useI18nAdmin();

    let forceDelete = $state(false);
    let linkedUsers: ProviderLinkedUserResponse[] = $state([]);

    onMount(async () => {
        let res = await fetchGet(`/auth/v1/providers/${provider.id}/delete_safe`);

        // If there are any linked users, the backend will return 406 instead of 200
        // to make it as clear as possible, that it is NOT safe to delete.
        if (res.status === 406 && res.error) {
            linkedUsers = res.error as unknown as ProviderLinkedUserResponse[];
        }
    });
</script>

<DeleteAction
    title={ta.providers.delete.areYouSure}
    name={provider.name}
    confirmDisabled={linkedUsers.length > 0 && !forceDelete}
    run={async () => {
        let res = await fetchDelete(`/auth/v1/providers/${provider.id}`);
        return res.error?.message;
    }}
    onDone={onSave}
>
    {#if linkedUsers.length > 0}
        <p class="text-destructive font-semibold">{ta.providers.delete.isInUse1}</p>
        <p class="text-muted-foreground text-sm">{ta.providers.delete.isInUse2}</p>

        <div class="rounded-xl border p-1">
            <Expandable>
                {#snippet summary()}
                    {ta.providers.delete.linkedUsers}
                {/snippet}
                {#snippet details()}
                    <div class="grid max-h-60 gap-1 overflow-y-auto">
                        {#each linkedUsers as user (user.id)}
                            <div>
                                {user.email}
                                <span class="text-muted-foreground font-mono"> / {user.id}</span>
                            </div>
                        {/each}
                    </div>
                {/snippet}
            </Expandable>
        </div>

        <InputCheckbox ariaLabel={ta.providers.delete.forceDelete} bind:checked={forceDelete}>
            {ta.providers.delete.forceDelete}
        </InputCheckbox>
    {/if}
</DeleteAction>
