<script lang="ts">
    import { tx } from '$lib/text';
    import Msg from '$lib5/Msg.svelte';
    import Modal from '$lib/Modal.svelte';
    import Button from '$lib/button/Button.svelte';
    import { fetchPost, fetchPut } from '$api/fetch';
    import type { PamHostSecretResponse } from '$api/types/pam';
    import HiddenValueArea from '$lib/HiddenValueArea.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useI18n } from '$state/i18n.svelte';

    let {
        hostId,
    }: {
        hostId: string;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    let closeModal: undefined | (() => void) = $state();
    let showModal = $state(false);

    let err = $state('');
    let secret = $state('');
    let url = $derived(`/auth/v1/pam/hosts/${hostId}/secret`);

    async function fetchSecret() {
        let res = await fetchPost<PamHostSecretResponse>(url);
        if (res.body) {
            secret = res.body.secret;
        } else {
            err = res.error?.message || 'Error';
        }
    }

    function onclick() {
        fetchSecret();
        showModal = true;
    }

    async function rotate() {
        let res = await fetchPut<PamHostSecretResponse>(url);
        if (res.body) {
            secret = res.body.secret;
        } else {
            err = res.error?.message || 'Error';
        }
    }
</script>

<div>
    <Button level={2} {onclick}>
        {ta.pam.secretShow}
    </Button>
    <Modal bind:showModal bind:closeModal>
        <div class="grid gap-4">
            <h1 class="text-lg font-semibold">Secret</h1>

            {#key secret}
                <HiddenValueArea ariaLabel={tx('lblSecret')} rows={3} value={secret} />
            {/key}

            <div class="flex gap-2">
                <Button onclick={rotate}>
                    {ta.pam.secretRotate}
                </Button>
                <Button level={2} onclick={() => closeModal?.()}>
                    {t.common.close}
                </Button>
            </div>

            <Msg {err} />
        </div>
    </Modal>
</div>
