<script lang="ts">
    import { tx } from '$lib/text';
    import { editGuard } from '$lib/unsaved.svelte';
    import { onDestroy } from 'svelte';
    import Msg from '$lib5/Msg.svelte'
    ;import FormSection from '$lib5/FormSection.svelte';
    import Button from '$lib5/button/Button.svelte';
    import ProviderLogo from '../../ProviderLogo.svelte';
    import type { ProviderRequest, ProviderResponse } from '$api/types/auth_provider.ts';
    import IconCheck from '$icons/IconCheck.svelte';
    import Form from '$lib5/form/Form.svelte';
    import { fetchDelete, fetchPut } from '$api/fetch';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import LabeledValue from '$lib5/LabeledValue.svelte';
    import InputCheckbox from '$lib5/form/InputCheckbox.svelte';
    import InputFile from '$lib5/form/InputFile.svelte';
    import { genKey } from '$utils/helpers';
    import ProviderConfigURLs from '$lib/admin/providers/blocks/ProviderConfigURLs.svelte';
    import { presetLogoFor, uploadPresetLogo } from './presetLogos';
    import ProviderConfigClaims from '$lib/admin/providers/blocks/ProviderConfigClaims.svelte';
    import ProviderConfigClientInfo from '$lib/admin/providers/blocks/ProviderConfigClientInfo.svelte';
    import ProviderClaimMappings from '$lib/admin/providers/blocks/ProviderClaimMappings.svelte';
    import { slide } from 'svelte/transition';

    let {
        provider = $bindable(),
        onSave = $bindable(),
    }: {
        provider: ProviderResponse;
        onSave: () => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    const inputWidth = 'min(calc(100dvw - .5rem), 30rem)';

    let isLoading = $state(false);
    let err = $state('');
    let success = $state(false);
    let logoKey = $state(genKey());

    let urlImg = $derived(`/auth/v1/providers/${provider.id}/img`);

    $effect(() => {
        if (provider.id) {
            provider.client_secret = provider.client_secret || '';
            provider.admin_claim_path = provider.admin_claim_path || '';
            provider.admin_claim_value = provider.admin_claim_value || '';
            provider.mfa_claim_path = provider.mfa_claim_path || '';
            provider.mfa_claim_value = provider.mfa_claim_value || '';
        }
    });

    $effect(() => {
        if (provider.scope) {
            provider.scope = provider.scope.replaceAll('+', ' ');
        }
    });

    let presetLogo = $derived(presetLogoFor(provider.name));
    let presetBusy = $state(false);

    async function usePresetLogo() {
        if (!presetLogo) return;
        presetBusy = true;
        if (await uploadPresetLogo(provider.id, presetLogo)) {
            logoKey = genKey();
        } else {
            err = 'The logo could not be uploaded';
        }
        presetBusy = false;
    }

    async function onLogoDelete() {
        let res = await fetchDelete(urlImg);
        if (res.error) {
            err = res.error.message;
        } else {
            logoKey = genKey();
        }
    }

    const edits = editGuard(() => provider);
    // the form edits the list's own object: throwing changes away means loading it again
    onDestroy(() => edits.dirty && onSave?.());

    async function onSubmit(form: HTMLFormElement, params: URLSearchParams) {
        err = '';

        if (
            provider.client_secret &&
            !(provider.client_secret_basic || provider.client_secret_post)
        ) {
            err = ta.providers.config.errNoAuthMethod;
            return;
        }
        if (!provider.use_pkce && !provider.client_secret) {
            err = ta.providers.config.errConfidential;
            return;
        }

        let payload: ProviderRequest = {
            name: provider.name,
            typ: provider.typ,
            enabled: provider.enabled,

            issuer: provider.issuer,
            authorization_endpoint: provider.authorization_endpoint,
            token_endpoint: provider.token_endpoint,
            userinfo_endpoint: provider.userinfo_endpoint || undefined,

            use_pkce: provider.use_pkce,
            client_secret_basic: provider.client_secret_basic,
            client_secret_post: provider.client_secret_post,
            auto_onboarding: provider.auto_onboarding,
            auto_link: provider.auto_link,
            trust_mfa: provider.trust_mfa,
            hide_login: provider.hide_login,
            claim_mappings: provider.claim_mappings?.length ? provider.claim_mappings : undefined,

            client_id: provider.client_id,
            client_secret: provider.client_secret || undefined,
            scope: provider.scope.trim(),

            admin_claim_path: provider.admin_claim_path || undefined,
            admin_claim_value: provider.admin_claim_value || undefined,
            mfa_claim_path: provider.mfa_claim_path || undefined,
            mfa_claim_value: provider.mfa_claim_value || undefined,
        };

        let res = await fetchPut(form.action, payload);
        if (res.error) {
            err = res.error.message;
        } else {
            edits.reset();
            success = true;
            onSave();
            setTimeout(() => {
                success = false;
            }, 3000);
        }
    }
</script>

<div class="max-w-3xl" {@attach edits.watch}>
    <Form action={`/auth/v1/providers/${provider.id}`} {onSubmit}>
        <FormSection title={ta.providers.config.sections.access}>
            <LabeledValue label="ID" mono>
                {provider.id}
            </LabeledValue>
            <InputCheckbox ariaLabel={ta.common.enabled} bind:checked={provider.enabled}>
                {ta.common.enabled}
            </InputCheckbox>
            <InputCheckbox ariaLabel="Auto-Onboarding" bind:checked={provider.auto_onboarding}>
                Auto-Onboarding
            </InputCheckbox>
            <InputCheckbox ariaLabel={ta.providers.config.autoLink} bind:checked={provider.auto_link}>
                {ta.providers.config.autoLink}
            </InputCheckbox>
            {#if provider.auto_link}
                <div class="grid gap-1 text-sm" transition:slide={{ duration: 150 }}>
                    <p class="text-muted-foreground">{ta.providers.config.autoLinkDesc1}</p>
                    <p class="text-destructive">{ta.providers.config.autoLinkDesc2}</p>
                </div>
            {/if}
            <InputCheckbox ariaLabel={ta.providers.config.hideLogin} bind:checked={provider.hide_login}>
                {ta.providers.config.hideLogin}
            </InputCheckbox>
            {#if provider.hide_login}
                <p class="text-muted-foreground text-sm" transition:slide={{ duration: 150 }}>
                    {ta.providers.config.hideLoginDesc}
                </p>
            {/if}
            <InputCheckbox ariaLabel={tx('trustMfaProvider')} bind:checked={provider.trust_mfa}>
                {tx('trustMfaProvider')}
            </InputCheckbox>
            {#if provider.trust_mfa}
                <div class="grid gap-1 text-sm" transition:slide={{ duration: 150 }}>
                    <p class="text-muted-foreground">
                        Every login through this provider counts as an MFA login, so clients that force
                        MFA accept it and the user is not asked for a second factor again. Use this only
                        when the provider enforces its own second factor for every account.
                    </p>
                    <p class="text-destructive">
                        CAUTION: If the provider allows password-only accounts, such as a public Google
                        account, a client that forces MFA can then be entered without any second factor.
                    </p>
                </div>
            {/if}
        </FormSection>

        <FormSection title={ta.providers.config.sections.endpoints}>
            <ProviderConfigURLs
                bind:issuer={provider.issuer}
                bind:authorizationEndpoint={provider.authorization_endpoint}
                bind:tokenEndpoint={provider.token_endpoint}
                bind:userinfoEndpoint={provider.userinfo_endpoint}
                {inputWidth}
            />
        </FormSection>

        <FormSection title={ta.providers.config.sections.client}>
            <ProviderConfigClientInfo
                bind:scope={provider.scope}
                bind:name={provider.name}
                bind:clientId={provider.client_id}
                bind:clientSecret={provider.client_secret}
                bind:clientSecretBasic={provider.client_secret_basic}
                bind:clientSecretPost={provider.client_secret_post}
                usePKCE={provider.use_pkce}
                {inputWidth}
            >
                {#snippet clientControls()}
                    <InputCheckbox ariaLabel="PKCE" bind:checked={provider.use_pkce}>PKCE</InputCheckbox>
                {/snippet}
            </ProviderConfigClientInfo>
        </FormSection>

        <FormSection title={ta.providers.config.sections.claims}>
            <ProviderConfigClaims
                bind:adminClaimPath={provider.admin_claim_path}
                bind:adminClaimValue={provider.admin_claim_value}
                bind:mfaClaimPath={provider.mfa_claim_path}
                bind:mfaClaimValue={provider.mfa_claim_value}
                {inputWidth}
            />
        </FormSection>

        <FormSection title={ta.providers.config.sections.roleGroupMapping}>
            <ProviderClaimMappings bind:claimMappings={provider.claim_mappings} {inputWidth} />
        </FormSection>

        <FormSection title={tx('logo')}>
            <div class="flex flex-wrap items-center gap-3">
                {#key logoKey}
                    <ProviderLogo providerId={provider.id} onDelete={onLogoDelete} />
                {/key}
                <InputFile
                    method="PUT"
                    url={urlImg}
                    fileName="logo"
                    onSuccess={() => (logoKey = genKey())}
                />
                {#if presetLogo}
                    <Button level={3} onclick={usePresetLogo} isLoading={presetBusy}>{tx('usePresetLogo')}</Button>
                {/if}
            </div>
        </FormSection>

        <div class="flex flex-wrap items-center gap-3">
            {#if edits.dirty}
                <Button type="submit" {isLoading}>
                    {t.common.save}
                </Button>
            {/if}
            <Msg {success} {err} />
        </div>
    </Form>
</div>
