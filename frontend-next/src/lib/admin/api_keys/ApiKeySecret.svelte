<script lang="ts">
    import Msg from '$lib5/Msg.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { slide } from 'svelte/transition';
    import HiddenValueArea from '$lib5/HiddenValueArea.svelte';
    import type { ApiKeyResponse } from '$api/types/api_keys.ts';
    import { fetchPut } from '$api/fetch';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import InputPassword from '$lib5/form/InputPassword.svelte';
    import FormSection from '$lib5/FormSection.svelte';
    import { Cog, TriangleAlert } from '@lucide/svelte';
    import Modal from '$lib5/Modal.svelte';
    import EntityName from '$lib5/EntityName.svelte';

    let {
        key,
    }: {
        key: ApiKeyResponse;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    let err = $state('');
    let generating = $state(false);
    let showConfirm = $state(false);
    let secret = $state('');
    let curl = $state('');
    let curlPretty = $state('');

    $effect(() => {
        if (key.name) {
            secret = '';
        }
    });

    async function generateSecret() {
        showConfirm = false;
        if (generating) return;
        generating = true;
        err = '';
        let res = await fetchPut<string>(`/auth/v1/api_keys/${key.name}/secret`);
        generating = false;

        if (res.text) {
            secret = res.text;
            curl = `curl -s -H 'Authorization: API-Key ${res.text}' ${window.location.origin}/auth/v1/api_keys/${key.name}/test`;
            curlPretty = `${curl} | jq`;
        } else {
            err = res.error?.message || 'Error';
        }
    }
</script>

<div class="grid max-w-2xl gap-4">
    <FormSection title={ta.api_key.secret}>
        {#snippet actions()}
            <Button level={!secret ? 1 : 3} onclick={() => (showConfirm = true)} isLoading={generating}>
                <Cog class="size-4" />
                {t.passwordReset.generate}
            </Button>
        {/snippet}

        <p class="text-muted-foreground text-sm">{ta.api_key.generate1}</p>
        <div
            class="flex items-start gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm"
            role="note"
        >
            <TriangleAlert class="mt-0.5 size-4 shrink-0 text-amber-500" />
            <p>{ta.api_key.generate2}</p>
        </div>

        {#if secret}
            <div transition:slide={{ duration: 150 }}>
                <!-- keyed: every newly generated secret starts hidden again, like upstream -->
                {#key secret}
                    <InputPassword
                        autocomplete="off"
                        value={secret}
                        label="API Key"
                        placeholder="API Key"
                        disabled
                        showCopy
                    />
                {/key}
            </div>
        {/if}
        <Msg {err} />
    </FormSection>

    {#if secret}
        <div transition:slide={{ duration: 150 }}>
            <FormSection title={ta.api_key.examples}>
                <div class="grid gap-2 text-sm">
                    <p class="text-muted-foreground">{@html ta.api_key.generate3}</p>
                    <p>
                        <code class="bg-muted rounded px-2 py-1 font-semibold">{'API-Key <api_key>'}</code>
                    </p>
                </div>

                <div class="grid gap-2 text-sm">
                    <p class="text-muted-foreground">{@html ta.api_key.generate4}</p>
                    {#key curlPretty}
                        <HiddenValueArea ariaLabel="curl text command with jq" rows={5} value={curlPretty} />
                    {/key}
                </div>

                <div class="grid gap-2 text-sm">
                    <p class="text-muted-foreground">{@html ta.api_key.generate5}</p>
                    {#key curl}
                        <HiddenValueArea ariaLabel="curl text command simple" rows={5} value={curl} />
                    {/key}
                </div>
            </FormSection>
        </div>
    {/if}
</div>

<Modal bind:showModal={showConfirm} ariaLabel="Generate a new secret" class="max-w-[calc(100vw-3rem)] sm:max-w-md">
    <h3 class="pr-6 text-base leading-snug font-semibold sm:text-lg">Generate a new secret?</h3>
    <EntityName name={key.name} mono />
    <p class="flex items-start gap-2 rounded-md border border-amber-500/40 bg-amber-500/10 p-3 text-sm">
        <TriangleAlert class="mt-0.5 size-4 shrink-0 text-amber-500" />
        <span>
            The current secret stops working immediately. Every request that still uses it will fail until it is updated
            with the new secret. This cannot be undone.
        </span>
    </p>
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (showConfirm = false)}>{t.common.cancel}</Button>
        <Button level={-1} onclick={generateSecret}><Cog class="size-4" />{t.passwordReset.generate}</Button>
    </div>
</Modal>
