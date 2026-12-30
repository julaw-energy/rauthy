<script lang="ts">
    import Msg from '$lib5/Msg.svelte';
    import { onMount } from 'svelte';
    import Button from '$lib5/button/Button.svelte';
    import { fetchGet, fetchPost } from '$api/fetch';
    import type { EncKeyMigrateRequest, EncKeysResponse } from '$api/types/enc_keys.ts';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import Options from '$lib5/Options.svelte';
    import FormSection from '$lib5/FormSection.svelte';
    import Expandable from '$lib5/Expandable.svelte';
    import Modal from '$lib5/Modal.svelte';
    import EntityName from '$lib5/EntityName.svelte';
    import TriangleAlert from '@lucide/svelte/icons/triangle-alert';
    import { useI18n } from '$state/i18n.svelte';

    let ta = useI18nAdmin();
    let t = useI18n();
    let showConfirm = $state(false);

    let err = $state('');
    let isLoading = $state(true);
    let activeKey = $state('');
    let migrateKey = $state('');
    let keys: string[] = $state([]);
    let success = $state(false);

    onMount(async () => {
        let res = await fetchGet<EncKeysResponse>('/auth/v1/encryption/keys');
        if (res.body) {
            keys = res.body.keys;
            activeKey = res.body.active;
            migrateKey = res.body.active;
        } else {
            err = res.error?.message || 'Error';
        }
        isLoading = false;
    });

    async function migrate() {
        isLoading = true;

        let payload: EncKeyMigrateRequest = {
            key_id: migrateKey,
        };
        let res = await fetchPost('/auth/v1/encryption/migrate', payload);
        if (res.error) {
            err = res.error.message;
        } else {
            success = true;
            setTimeout(() => {
                success = false;
            }, 4000);
        }

        isLoading = false;
    }
</script>

<div class="grid max-w-3xl gap-4">
    <h2 class="text-xl font-semibold">{ta.docs.encKeys.header}</h2>

    <FormSection title={ta.docs.encKeys.keysAvailable}>
        {#if activeKey}
            <ul class="divide-y rounded-lg border" role="list">
                {#each keys as key (key)}
                    <li class="flex items-center justify-between gap-2 px-3 py-2">
                        <code class="min-w-0 font-mono text-sm break-all">{key}</code>
                        {#if key === activeKey}
                            <span class="bg-primary/15 text-primary shrink-0 rounded-md px-2 py-0.5 text-xs font-medium">
                                {ta.docs.encKeys.keyActive}
                            </span>
                        {/if}
                    </li>
                {/each}
            </ul>
        {/if}
        <div class="rounded-lg border p-1">
            <Expandable>
                {#snippet summary()}{t.common.details}{/snippet}
                {#snippet details()}
                    <div class="text-muted-foreground grid gap-2">
                        <p>{ta.docs.encKeys.p1}</p>
                        <p>{ta.docs.encKeys.p2}</p>
                    </div>
                {/snippet}
            </Expandable>
        </div>
    </FormSection>

    <FormSection title={ta.docs.encKeys.migrate}>
        <p class="text-muted-foreground text-sm">{ta.docs.encKeys.p3}</p>
        {#if keys.length > 1}
            <div class="grid max-w-sm gap-1">
                <span class="text-sm font-medium">{ta.docs.encKeys.migrateToKey}</span>
                <Options ariaLabel={ta.docs.encKeys.migrateToKey} options={keys} bind:value={migrateKey} />
            </div>
            <div class="flex items-center gap-3">
                <Button onclick={() => (showConfirm = true)} {isLoading}>
                    {ta.docs.encKeys.migrate}
                </Button>
                <Msg {success} />
            </div>
        {:else if !isLoading && !err}
            <p class="text-muted-foreground text-sm">{ta.docs.encKeys.pNotPossible}</p>
        {/if}
        <Msg {err} />
    </FormSection>
</div>

<Modal bind:showModal={showConfirm} ariaLabel={ta.docs.encKeys.migrate} class="max-w-[calc(100vw-3rem)] sm:max-w-md">
    <h3 class="pr-6 text-base leading-snug font-semibold sm:text-lg">{ta.docs.encKeys.migrate}?</h3>
    <p class="text-sm">{ta.docs.encKeys.migrateToKey}:</p>
    <EntityName name={migrateKey} mono />
    <p class="flex items-start gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
        <TriangleAlert class="mt-0.5 size-4 shrink-0 text-amber-500" />
        <span>
            Every stored secret is re-encrypted with this key. On a big dataset this can take a while. Make sure the
            key stays available in the configuration, otherwise the data can no longer be read.
        </span>
    </p>
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (showConfirm = false)}>{t.common.cancel}</Button>
        <Button
            onclick={() => {
                showConfirm = false;
                migrate();
            }}
        >
            {ta.docs.encKeys.migrate}
        </Button>
    </div>
</Modal>
