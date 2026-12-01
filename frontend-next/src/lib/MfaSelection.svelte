<script lang="ts">
    import { onMount } from 'svelte';
    import Button from '$lib5/button/Button.svelte';
    import Modal from '$lib5/Modal.svelte';
    import IconKey from '$icons/IconKey.svelte';
    import IconEnvelope from '$icons/IconEnvelope.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import type { ActiveOtp } from '$api/types/authorize.ts';
    import type { OtpResponse } from '$api/types/otp.ts';

    let {
        activeOtps,
        isDisabled = false,
        onSelect,
        onError,
    }: {
        activeOtps?: ActiveOtp[] | OtpResponse[];
        isDisabled?: boolean;
        onSelect: (kind: 'webauthn' | 'otp') => void;
        onError: (error: string) => void;
    } = $props();

    let t = useI18n();

    let showModal = $state(false);
    // a selection unmounts this component, which must not count as a cancel
    let selected = false;

    onMount(() => {
        showModal = true;
    });

    function select(kind: 'webauthn' | 'otp') {
        selected = true;
        onSelect(kind);
    }

    function onModalClose() {
        if (!selected) {
            onError(t.mfa.requestCanceled);
        }
    }
</script>

<Modal bind:showModal onClose={onModalClose} ariaLabel={t.authorize.mfaSelectionDesc} class="sm:max-w-sm">
    <div class="grid gap-3">
        <p class="text-sm">{t.authorize.mfaSelectionDesc}</p>

        <Button
            ariaLabel={t.authorize.usePasskey}
            onclick={() => select('webauthn')}
            {isDisabled}
            class="w-full"
        >
            <IconKey width="1.2rem" />
            {t.authorize.usePasskey}
        </Button>

        {#if activeOtps && activeOtps.length > 0}
            <Button
                level={2}
                ariaLabel={t.authorize.useEmailCode}
                onclick={() => select('otp')}
                {isDisabled}
                class="w-full"
            >
                <IconEnvelope width="1.2rem" />
                {t.authorize.useEmailCode}
            </Button>
        {/if}
    </div>
</Modal>
