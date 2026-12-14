<script lang="ts">
    import Button from '$lib5/button/Button.svelte';
    import {
        IS_DEV,
        PKCE_VERIFIER,
        REDIRECT_URI,
        TPL_AUTH_PROVIDERS,
        TPL_CLIENT_NAME,
        TPL_REG_ACC_INIT_IMMEDIATE,
        TPL_RESTRICTED_EMAIL_DOMAIN,
        TPL_USER_VALUES_CONFIG,
    } from '$utils/constants.ts';
    import Input from '$lib5/form/Input.svelte';
    import InputPassword from '$lib5/form/InputPassword.svelte';
    import PasswordPolicy from '$lib5/PasswordPolicy.svelte';
    // FORK: our page frame instead of upstream's PublicPage, and the gender field
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import InputGender from '$lib5/form/InputGender.svelte';
    import * as Card from '$lib/components/ui/card';
    import LangSelector from '$lib5/LangSelector.svelte';
    import Main from '$lib5/Main.svelte';
    import ContentCenter from '$lib5/ContentCenter.svelte';
    import ThemeSwitch from '$lib5/ThemeSwitch.svelte';
    import { useI18n } from '$state/i18n.svelte.ts';
    import Template from '$lib5/Template.svelte';
    import { useParam } from '$state/param.svelte.ts';
    import Form from '$lib5/form/Form.svelte';
    import {
        PATTERN_ALNUM,
        PATTERN_CITY,
        PATTERN_PHONE,
        PATTERN_STREET,
        PATTERN_USER_NAME,
    } from '$utils/patterns.ts';
    import type { NewUserRegistrationRequest } from '$api/types/register.ts';
    import { fetchGet, fetchPost } from '$api/fetch.ts';
    import type { ToSLatestResponse } from '$api/types/tos.ts';
    import { fetchSolvePow } from '$utils/pow.ts';
    import TosAccept from '$lib5/TosAccept.svelte';
    import type { UserValuesConfig } from '$api/templates/UserValuesConfig.ts';
    import InputDateTimeCombo from '$lib5/form/InputDateTimeCombo.svelte';
    import TZSelect from '$lib5/TZSelect.svelte';
    import type { UserValuesRequest } from '$api/types/user.ts';
    import type { AuthProviderTemplate } from '$api/templates/AuthProvider.ts';
    import ButtonAuthProvider from '$lib5/ButtonAuthProvider.svelte';
    import { generateNonce, generatePKCE } from '$utils/pkce.ts';
    import type { ProviderLoginRequest } from '$api/types/auth_provider.ts';
    import { execProviderLogin } from '$utils/login.ts';
    import { emailDomainMatches, genKey, saveCsrfToken, generatePassword } from '$utils/helpers.ts';
    import type { SessionInfoResponse } from '$api/types/session.ts';
    import LoginConsent from '$lib5/LoginConsent.svelte';
    import type { ConsentContentTemplate } from '$api/templates/ConsentContent.ts';
    import type { RegAccInitImmediate } from '$api/templates/RegAccInitImmediate.ts';

    let t = useI18n();

    let refEmail: undefined | HTMLInputElement = $state();

    let restrictedDomains: string[] = $state([]);
    let accInit: undefined | RegAccInitImmediate = $state();
    let passwordConfirm = $state('');
    let policyAccepted = $state(false);
    let reportValidityNew: undefined | (() => void) = $state();
    let reportValidityConfirm: undefined | (() => void) = $state();
    let config: undefined | UserValuesConfig = $state();
    let redirectUri = useParam('redirect_uri');
    let providers: AuthProviderTemplate[] = $state([]);
    // the name of the `rauthy` client, which a provider sign-up asks the consent for
    let clientName = $state('Rauthy');
    // `hide_login` providers are never rendered on this page
    let visibleProviders = $derived(providers.filter(p => !p.hide_login));

    let accInitImmediate = $derived(accInit?.enabled === true);
    let passwordPolicy = $derived(accInit?.password_policy);

    let isLoading = $state(false);
    let err = $state('');
    let success = $state(false);

    // the consent a provider sign-up was answered with `consent_required` for
    let consent: undefined | ConsentContentTemplate = $state();
    let consentAccepted: string[] = $state([]);
    let consentConfirmed = $state(false);
    let consentChoicesFor: undefined | ConsentContentTemplate = $state.raw();

    let tos: undefined | ToSLatestResponse = $state();
    let noTosExists = $state(false);
    let usernameExists = $state(false);

    let values: NewUserRegistrationRequest = $state({
        email: '',
        pow: '',
    });
    let valuesActive = $state(1);

    let action = $derived(IS_DEV ? '/auth/v1/dev/register' : '/auth/v1/users/register');

    $effect(() => {
        refEmail?.focus();
    });

    $effect(() => {
        if (config) {
            let active = 1;

            if (config.preferred_username.preferred_username === 'required') {
                values.preferred_username = '';
                active += 1;
            }
            if (config.given_name === 'required') {
                values.given_name = '';
                active += 1;
            }
            if (accInitImmediate) {
                values.password = '';
                // the password and its confirmation are two inputs in the form
                active += 2;
            }
            if (config.family_name === 'required') {
                values.family_name = '';
                active += 1;
            }

            let uv: UserValuesRequest = {};
            if (config.birthdate === 'required') {
                uv.birthdate = '';
                active += 1;
            }
            // FORK: gender is a profile field of ours
            if (config.gender === 'required') {
                uv.gender = '';
                active += 1;
            }
            if (config.tz !== 'hidden') {
                uv.tz = 'UTC';
                active += 1;
            }
            if (config.street === 'required') {
                uv.street = '';
                active += 1;
            }
            if (config.zip === 'required') {
                uv.zip = '';
                active += 1;
            }
            if (config.city === 'required') {
                uv.city = '';
                active += 1;
            }
            if (config.country === 'required') {
                uv.country = '';
                active += 1;
            }
            if (config.phone === 'required') {
                uv.phone = '';
                active += 1;
            }

            for (let v of Object.keys(uv)) {
                if (v !== undefined) {
                    values.user_values = uv;
                    break;
                }
            }

            valuesActive = active;
        }
    });

    async function createSession() {
        let res = await fetchPost<SessionInfoResponse>('/auth/v1/oidc/session');
        if (res.status === 200) {
            // noop - 200 means we already have a valid session
        } else if (res.body?.csrf_token) {
            saveCsrfToken(res.body.csrf_token);
        } else {
            console.error(res.error);
        }
    }

    async function fetchTos() {
        tos = undefined;
        noTosExists = false;

        let res = await fetchGet<ToSLatestResponse>('/auth/v1/tos/latest');
        if (res.body) {
            tos = res.body;
        } else if (res.status === 204) {
            noTosExists = true;
        }
    }

    async function providerLogin(id: string) {
        let pkce = await generatePKCE();
        if (!pkce) {
            return;
        }

        // PKCE + nonce for the account login AFTER the provider login succeeds
        localStorage.setItem(PKCE_VERIFIER, pkce.verifier);
        // If we were able to generate PKCE, nonce generation will always succeed as well.
        // `genKey()` is just a fallback to make TS happy.
        let nonce = generateNonce() || genKey(64);
        const redirect_uri = `${window.location.origin}${REDIRECT_URI}`;

        isLoading = true;

        let payload: ProviderLoginRequest = {
            email: undefined,
            client_id: 'rauthy',
            redirect_uri,
            scopes: ['openid', 'profile', 'email'],
            state: 'account',
            nonce,
            code_challenge: pkce.challenge,
            code_challenge_method: 'S256',
            provider_id: id,
            pkce_challenge: '',
            pow: '',
            consent:
                consent && consentConfirmed
                    ? { content_hash: consent.content_hash, accepted_scopes: consentAccepted }
                    : undefined,
        };

        // provider login will fail without a session in at least init state
        await createSession();

        let res = await execProviderLogin(payload);
        isLoading = false;
        err = '';
        if (!res) {
            return;
        }
        if (res.status === 503) {
            err = t.authorize.busy;
        } else if (res.error?.error === 'consent_required') {
            try {
                consent = JSON.parse(res.error.message) as ConsentContentTemplate;
            } catch {
                err = res.error.message;
                return;
            }
            if (payload.consent) {
                // the confirmed consent was refused, because the content changed meanwhile
                err = t.authorize.consent.changed;
            }
        } else {
            err = res.error?.message || `HTTP ${res.status}`;
        }
    }

    async function onSubmit(form: HTMLFormElement, params: URLSearchParams) {
        success = false;
        err = '';

        if (!values.email) {
            return;
        }

        if (accInitImmediate) {
            if (!policyAccepted) {
                return;
            }
            if (values.password !== passwordConfirm) {
                err = t.passwordReset.passwordNoMatch;
                return;
            }
        }

        if (
            restrictedDomains.length > 0 &&
            !restrictedDomains.some(domain => emailDomainMatches(values.email, domain))
        ) {
            err = t.register.domainErr;
            return;
        }

        await fetchTos();

        if (tos) {
            // noop
        } else if (noTosExists) {
            await submitRegistration();
        } else {
            console.error('logic error in ToS fetch / accept');
        }
    }

    function generate() {
        if (!passwordPolicy) {
            return;
        }

        const pwd = generatePassword(passwordPolicy);
        values.password = pwd;
        passwordConfirm = pwd;

        requestAnimationFrame(() => {
            reportValidityNew?.();
            reportValidityConfirm?.();
        });
    }

    async function submitRegistration() {
        isLoading = true;

        values.pow = (await fetchSolvePow()) || '';
        values.redirect_uri = redirectUri.get();

        const res = await fetchPost(action, values);
        if (res.error) {
            let error = res.error.message || 'Error';
            if (error.includes('UNIQUE constraint')) {
                if (error.includes('email')) {
                    err = t.register.alreadyRegisteredEmail;
                } else {
                    err = t.register.alreadyRegisteredUsername;
                }
            } else {
                err = error;
            }
        } else {
            err = '';
            success = true;
            if (redirectUri) {
                setTimeout(() => {
                    window.location.replace(values.redirect_uri || '/auth/v1/account');
                }, 3000);
            }
        }

        isLoading = false;
    }

</script>

<svelte:head>
    <title>{t?.register.register || 'Register'}</title>
</svelte:head>

<Template id={TPL_RESTRICTED_EMAIL_DOMAIN} bind:value={restrictedDomains} />
<Template id={TPL_REG_ACC_INIT_IMMEDIATE} bind:value={accInit} />
<Template id={TPL_USER_VALUES_CONFIG} bind:value={config} />
<Template id={TPL_AUTH_PROVIDERS} bind:value={providers} />
<Template id={TPL_CLIENT_NAME} clientId="rauthy" bind:value={clientName} />

<Main>
    <ContentCenter>
        <Card.Root class="w-full {valuesActive > 5 ? 'max-w-3xl' : 'max-w-md'}">
            <Card.Header>
                <Card.Title class="text-xl">{t.register.userReg}</Card.Title>
                {#if restrictedDomains.length > 0}
                    <Card.Description>
                        {t.register.domainRestricted}<br />
                        {t.register.domainAllowed} <code class="bg-muted rounded px-1">@{restrictedDomains.join(', @')}</code>
                    </Card.Description>
                {/if}
            </Card.Header>
            <Card.Content>
                <Form {action} {onSubmit}>
                    {#if accInitImmediate && passwordPolicy}
                        <PasswordPolicy
                            bind:accepted={policyAccepted}
                            policy={passwordPolicy}
                            password={values.password ?? ''}
                        />
                    {/if}
                    <div class="grid gap-4 {valuesActive > 5 ? 'sm:grid-cols-2' : ''}">
                        <Input
                            bind:ref={refEmail}
                            typ="email"
                            name="email"
                            autocomplete="email"
                            label={t.common.email}
                            placeholder={t.common.email}
                            bind:value={values.email}
                            required
                        />
                        {#if accInitImmediate && passwordPolicy}
                            <!-- the account is set up right away, so the password is set here -->
                            <InputPassword
                                name="password"
                                autocomplete="new-password"
                                label={t.account.passwordNew}
                                placeholder={t.account.passwordNew}
                                bind:value={values.password}
                                maxLength={passwordPolicy.length_max}
                                bind:reportValidity={reportValidityNew}
                                showCopy={(values.password ?? '').length >= passwordPolicy.length_min}
                                required
                            />
                            <InputPassword
                                autocomplete="new-password"
                                label={t.account.passwordConfirm}
                                placeholder={t.account.passwordConfirm}
                                bind:value={passwordConfirm}
                                maxLength={passwordPolicy.length_max}
                                bind:reportValidity={reportValidityConfirm}
                                required
                            />
                            <div class="flex justify-end {valuesActive > 5 ? 'sm:col-span-2' : ''}">
                                <Button level={2} onclick={generate}>
                                    {t.passwordReset.generate}
                                </Button>
                            </div>
                        {/if}
                        {#if values.preferred_username !== undefined}
                            <Input
                                name="preferred_username"
                                autocomplete="off"
                                label={t.account.preferredUsername.preferredUsername}
                                placeholder={t.account.preferredUsername.preferredUsername}
                                bind:value={values.preferred_username}
                                required
                                isError={usernameExists}
                                errMsg={usernameExists
                                    ? t.account.preferredUsername.notAvailable
                                    : config?.preferred_username.pattern_hint}
                                pattern={config?.preferred_username.pattern_html}
                                onInput={() => (usernameExists = false)}
                            />
                        {/if}
                        {#if values.given_name !== undefined}
                            <Input
                                name="given_name"
                                autocomplete="given-name"
                                label={t.account.givenName}
                                placeholder={t.account.givenName}
                                bind:value={values.given_name}
                                pattern={PATTERN_USER_NAME}
                                required
                            />
                        {/if}
                        {#if values.family_name !== undefined}
                            <Input
                                name="family_name"
                                autocomplete="family-name"
                                label={t.account.familyName}
                                placeholder={t.account.familyName}
                                bind:value={values.family_name}
                                pattern={PATTERN_USER_NAME}
                                required
                            />
                        {/if}
                        {#if values.user_values?.birthdate !== undefined}
                            <InputDateTimeCombo
                                name="birthdate"
                                label={t.account.birthdate}
                                bind:value={values.user_values.birthdate}
                                required
                                withDelete
                            />
                        {/if}
                        {#if values.user_values?.gender !== undefined}
                            <InputGender
                                name="gender"
                                label={t.account.gender}
                                bind:value={values.user_values.gender}
                                required
                            />
                        {/if}
                        {#if values.user_values?.tz !== undefined && values.user_values?.tz != null}
                            <TZSelect bind:value={values.user_values.tz} />
                        {/if}

                        {#if values.user_values?.street !== undefined}
                            <Input
                                name="street"
                                autocomplete="street-address"
                                label={t.account.street}
                                placeholder={t.account.street}
                                bind:value={values.user_values.street}
                                required
                                maxLength={48}
                                pattern={PATTERN_STREET}
                            />
                        {/if}
                        {#if values.user_values?.zip !== undefined}
                            <Input
                                name="zip"
                                autocomplete="postal-code"
                                label={t.account.zip}
                                placeholder={t.account.zip}
                                bind:value={values.user_values.zip}
                                required
                                maxLength={24}
                                pattern={PATTERN_ALNUM}
                            />
                        {/if}
                        {#if values.user_values?.city !== undefined}
                            <Input
                                name="city"
                                autocomplete="address-level2"
                                label={t.account.city}
                                placeholder={t.account.city}
                                bind:value={values.user_values.city}
                                required
                                maxLength={48}
                                pattern={PATTERN_CITY}
                            />
                        {/if}
                        {#if values.user_values?.country !== undefined}
                            <Input
                                name="country"
                                autocomplete="country"
                                label={t.account.country}
                                placeholder={t.account.country}
                                bind:value={values.user_values.country}
                                required
                                maxLength={48}
                                pattern={PATTERN_CITY}
                            />
                        {/if}
                        {#if values.user_values?.phone !== undefined}
                            <Input
                                name="phone"
                                autocomplete="tel"
                                label={t.account.phone}
                                placeholder={t.account.phone}
                                bind:value={values.user_values.phone}
                                required
                                maxLength={32}
                                pattern={PATTERN_PHONE}
                            />
                        {/if}
                    </div>

                    <Button type="submit" {isLoading} class="w-full">{t.register.register}</Button>

                    {#if success}
                        <p class="text-primary text-center text-sm" role="status">
                            {t.register.success}<br />
                            {t.register.emailCheck}
                        </p>
                    {:else if err}
                        <ErrorAlert {err} />
                    {/if}

                    {#if visibleProviders.length > 0}
                        <div class="grid gap-2">
                            <div class="flex items-center gap-3">
                                <div class="bg-border h-px flex-1"></div>
                                <span class="text-muted-foreground text-xs">{t.register.orRegisterWith}</span>
                                <div class="bg-border h-px flex-1"></div>
                            </div>
                            {#if consent}
                                <LoginConsent
                                    {consent}
                                    {clientName}
                                    bind:accepted={consentAccepted}
                                    bind:confirmed={consentConfirmed}
                                    bind:choicesFor={consentChoicesFor}
                                    disabled={isLoading}
                                />
                            {/if}
                            {#each visibleProviders as provider (provider.id)}
                                <ButtonAuthProvider
                                    ariaLabel={`${t.register.orRegisterWith}: ${provider.name}`}
                                    {provider}
                                    onclick={() => providerLogin(provider.id)}
                                    isDisabled={!!consent && !consentConfirmed}
                                    {isLoading}
                                />
                            {/each}
                        </div>
                    {/if}
                </Form>
            </Card.Content>
        </Card.Root>

        {#if tos}
            <TosAccept
                {tos}
                forceAccept
                onToSAccept={submitRegistration}
                onToSCancel={() => (tos = undefined)}
                skipRequest
            />
        {/if}

        <ThemeSwitch absolute />
        <LangSelector absolute />
    </ContentCenter>
</Main>
