<script lang="ts">
    import MfaMethod from '$lib/MfaMethod.svelte';
    import EntityName from '$lib5/EntityName.svelte';
    import Modal from '$lib5/Modal.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import type { UserResponse } from '$api/types/user.ts';
    import { fetchDelete, fetchGet } from '$api/fetch';
    import type { PasskeyResponse } from '$api/types/webauthn.ts';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import UserPasskey from '$lib5/UserPasskey.svelte';
    import type { OtpResponse } from '$api/types/otp';
    import Template from '$lib5/Template.svelte';
    import { TPL_IS_OTP_ENABLED } from '$utils/constants';
    import { deleteOtp } from '$mfa/otp/mod';
    import UserOtp from '$lib5/UserOtp.svelte';

    let {
        user,
        onSave,
    }: {
        user: UserResponse;
        onSave: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    // the passkey or one-time password that waits for the confirmation
    let target: { kind: 'passkey' | 'otp'; id: string; name: string } | undefined = $state();

    async function confirmDelete() {
        if (!target) return;
        const { kind, id } = target;
        err = '';
        deleting = true;
        if (kind === 'passkey') await onDelete(id);
        else await onDeleteOtp(id);
        deleting = false;
        // an error stays in the dialog, the entry is still there
        if (!err) target = undefined;
    }

    // a failed delete; load errors belong to their own section
    let err = $state('');
    let deleting = $state(false);
    let passkeys: PasskeyResponse[] = $state([]);
    let loadingPasskeys = $state(true);
    let passkeyError = $state<string>();

    let otps: OtpResponse[] = $state([]);
    let loadingOtps = $state(false);
    let otpError = $state<string>();
    let isOtpEnabled = $state(false);

    $effect(() => {
        fetchPasskeys();
    });

    $effect(() => {
        if (isOtpEnabled) {
            fetchOtps();
        }
    });

    async function fetchPasskeys() {
        loadingPasskeys = true;
        let res = await fetchGet<PasskeyResponse[]>(`/auth/v1/users/${user.id}/webauthn`);
        passkeyError = res.body ? undefined : res.error?.message || 'Error';
        if (res.body) {
            passkeys = res.body;
        }
        loadingPasskeys = false;
    }

    async function onDelete(name: string) {
        let isLastKey = passkeys.length === 1;

        let res = await fetchDelete(
            `/auth/v1/users/${user.id}/webauthn/delete/${encodeURIComponent(name)}`,
            {},
        );
        if (res.status === 200) {
            await fetchPasskeys();

            // if this was the last key, we need to re-fetch the user to show the
            // correct "mfa enabled" status
            if (isLastKey) {
                onSave();
            }
        } else {
            err = res.error?.message || 'Error';
        }
    }

    async function fetchOtps() {
        loadingOtps = true;
        let res = await fetchGet<OtpResponse[]>(`/auth/v1/users/${user.id}/otp`);
        otpError = res.body ? undefined : res.error?.message || 'Error';
        if (res.body) {
            otps = res.body;
        }
        loadingOtps = false;
    }

    async function onDeleteOtp(id: string) {
        let res = await deleteOtp(user.id, id, undefined);
        if (res.error) {
            err = res.error || 'Error';
        } else {
            await fetchOtps();
        }
    }
</script>

<Template id={TPL_IS_OTP_ENABLED} bind:value={isOtpEnabled} />

<div class="mx-auto grid w-full max-w-2xl gap-4">
    <MfaMethod
        title={ta.users.mfa.webauthn.title}
        loading={loadingPasskeys}
        error={passkeyError}
        empty={passkeys.length === 0 ? ta.users.mfa.webauthn.noMfaKeys : undefined}
    >
        {#each passkeys as passkey (passkey.name)}
            <UserPasskey {passkey} showDelete onDelete={name => ((err = ''), (target = { kind: 'passkey', id: name, name }))} />
        {/each}
    </MfaMethod>

    {#if isOtpEnabled}
        <MfaMethod
            title={ta.users.mfa.otp.title}
            loading={loadingOtps}
            error={otpError}
            empty={otps.length === 0 ? ta.users.mfa.otp.noMfaOtps : undefined}
        >
            {#each otps as otp (otp.id)}
                <UserOtp
                    {otp}
                    showInactive
                    onDelete={id => ((err = ''), (target = { kind: 'otp', id, name: otp.name ?? '' }))}
                />
            {/each}
        </MfaMethod>
    {/if}
</div>

<Modal bind:showModal={() => !!target, v => !v && (target = undefined)} ariaLabel={t.common.delete}>
    <h3 class="text-lg font-semibold">{t.common.delete}?</h3>
    {#if target}
        <EntityName name={target.name} mono />
        <p class="text-muted-foreground text-sm">
            {@html (target.kind === 'passkey' ? ta.users.mfa.webauthn : ta.users.mfa.otp).mfaDelete2}
        </p>
    {/if}
    {#if err}
        <p class="text-destructive text-sm" role="alert">{err}</p>
    {/if}
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (target = undefined)} isDisabled={deleting}>{t.common.cancel}</Button>
        <Button level={-1} onclick={confirmDelete} isLoading={deleting}>{t.common.delete}</Button>
    </div>
</Modal>
