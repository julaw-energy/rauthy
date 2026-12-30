<script lang="ts">

    import { normalizeClientUri, saveCsrfToken } from '$utils/helpers.ts';
    import { formatDateFromTs } from '$lib5/dateFormat.svelte';
    import Button from '$lib5/button/Button.svelte';
    import WebauthnRequest from '$lib5/WebauthnRequest.svelte';
    import Input from '$lib5/form/Input.svelte';
    import {
        IS_DEV,
        TPL_AUTH_PROVIDERS,
        TPL_CLIENT_FAVICON_UPDATED,
        TPL_CLIENT_LOGO_UPDATED,
        TPL_CLIENT_NAME,
        TPL_CLIENT_URL,
        TPL_CONSENT_CONTENT,
        TPL_CSRF_TOKEN,
        TPL_IS_REG_OPEN,
        TPL_LOGIN_ACTION,
        TPL_PASSKEY_REG_TYPE,
        TPL_ATPROTO_ID,
        TPL_PASSWORD_RESET_LINK_ALWAYS,
    } from '$utils/constants.js';
    import IconHome from '$icons/IconHome.svelte';
    // FORK: our page frame instead of upstream's PublicPage
    import Main from '$lib5/Main.svelte';
    import ContentCenter from '$lib5/ContentCenter.svelte';
    import TopSwitches from '$lib5/TopSwitches.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import * as Card from '$lib/components/ui/card';
    import { useI18n } from '$state/i18n.svelte.ts';
    import Template from '$lib5/Template.svelte';
    import { useParam } from '$state/param.svelte.ts';
    import { startKeepAlive } from '$utils/keepAlive.ts';
    import type { AuthProviderTemplate } from '$api/templates/AuthProvider.ts';
    import InputPassword from '$lib5/form/InputPassword.svelte';
    import type { WebauthnAdditionalData } from '$mfa/webauthn/types.ts';
    import { fetchGet, fetchPost, type IResponse } from '$api/fetch.ts';
    import type {
        ActiveOtp,
        CodeChallengeMethod,
        LoginConsent as LoginConsentData,
        LoginRefreshRequest,
        LoginRequest,
        LoginResponse,
        RequestResetRequest,
    } from '$api/types/authorize.ts';
    import Form from '$lib5/form/Form.svelte';
    import ButtonAuthProvider from '$lib5/ButtonAuthProvider.svelte';
    import { onMount, untrack } from 'svelte';
    import type { SessionInfoResponse } from '$api/types/session.ts';
    import ClientLogo from '$lib5/ClientLogo.svelte';
    import type { ProviderLoginRequest } from '$api/types/auth_provider.ts';
    import { fetchSolvePow } from '$utils/pow.ts';
    import { PATTERN_ATPROTO_ID } from '$utils/patterns.ts';
    import type { ToSAwaitLoginResponse, ToSLatestResponse } from '$api/types/tos.ts';
    import TosAccept from '$lib5/TosAccept.svelte';
    import { execProviderLogin } from '$utils/login.ts';
    import Modal from '$lib5/Modal.svelte';
    import Loading from '$lib5/Loading.svelte';
    import OtpRequest from '$lib5/OtpRequest.svelte';
    import type { MfaPurpose } from '$api/types/mfa.ts';
    import type { OtpAdditionalData } from '$mfa/otp/types.ts';
    import IconKey from '$icons/IconKey.svelte';
    import LoginConsent from '$lib5/LoginConsent.svelte';
    import type { ConsentContentTemplate } from '$api/templates/ConsentContent.ts';
    import MfaSelection from '$lib5/MfaSelection.svelte';

    const inputWidth = '100%';

    // Minimum distance between two session-expired reloads. A reload restarts the whole authorize
    // flow, so a second one right after the first means the backend does not provide a session at
    // all - lowering this only shortens the loop a broken backend can run in.
    const SESSION_EXPIRED_RELOAD_MIN_MS = 30_000;
    const KEY_SESSION_EXPIRED_RELOAD = 'rauthy_session_expired_reload';

    let t = useI18n();

    let authorizeUrl = $derived(IS_DEV ? '/auth/v1/dev/authorize' : '/auth/v1/oidc/authorize');

    let clientId = useParam('client_id').get();
    let clientName = $state('');
    // we can't use undefined to avoid a JSON error in the Template component
    let clientFaviconUpdated = $state(-1);
    let clientLogoUpdated = $state(-1);
    let clientUri = $state('');
    let clientUriNormalized = $state('');
    let redirectUri = useParam('redirect_uri').get();
    let nonce = useParam('nonce').get();
    let idpHint = useParam('idp_hint').get();
    let scopes = useParam('scope').get()?.split(' ') || [];
    let fwda = useParam('fwda').get() === 'true' || undefined;

    let refPassword: undefined | HTMLInputElement = $state();

    let stateParam = useParam('state').get();
    let challenge = useParam('code_challenge').get();
    let challengeMethod: CodeChallengeMethod = useParam(
        'code_challenge_method',
    ).get() as CodeChallengeMethod;
    // RFC 8707 resource indicator forwarded into the login request
    let resource = useParam('resource').get();
    let existingMfaUser: undefined | string = $state();
    let providers: AuthProviderTemplate[] = $state([]);
    let mfaPurpose: undefined | MfaPurpose = $state();
    let mfaKind: undefined | 'webauthn' | 'otp' | 'selection' = $state();
    let activeOtps: undefined | ActiveOtp[] = $state();

    let isLoading = $state(false);
    let isAutoRefreshing = $state(false);
    let err = $state('');
    let loginAction = $state('');
    let csrfToken = $state('');
    let needsPassword = $state(false);
    let clientMfaForce = $state(false);
    let showReset = $state(false);
    let showResetRequest = $state(false);
    let resetLinkAlways = $state(false);
    let emailSuccess = $state(false);
    let tooManyRequests = $state(false);
    let emailAfterSubmit = $state('');
    let isRegOpen = $state(false);
    // `webauthn.passkey_reg_type`: without Resident Keys, the Passkey button can never find one
    let passkeyRegType = $state('default resident_key');
    let isPasskeyDiscoverable = $derived(passkeyRegType.split(' ').includes('resident_key'));
    // `hide_login` providers are never rendered, but stay in `providers` for an `idp_hint` login
    let visibleProviders = $derived(providers.filter(p => !p.hide_login));
    let hasLoginAlternatives = $derived(isPasskeyDiscoverable || visibleProviders.length > 0);
    // the error of a failed Passkey button login, to show a hint with it
    let passkeyDiscoverErr = $state('');

    let atprotoId = $state('');
    let atprotoHandle = $state('');

    let isAtproto = $state(false);

    let email = $state(useParam('login_hint').get() || '');
    let password = $state('');
    let showPasswordInput = $derived(
        needsPassword && existingMfaUser !== email && !showReset && !isAtproto,
    );
    let showResetLink = $derived(
        !tooManyRequests &&
            (resetLinkAlways ? !showReset && !isAtproto : showResetRequest && showPasswordInput),
    );
    let showRegLink = $derived(
        isRegOpen &&
            !tooManyRequests &&
            !isAtproto &&
            !(resetLinkAlways ? showReset : showResetRequest),
    );

    // the consent to ask for before the login, if any
    let consent: undefined | ConsentContentTemplate = $state();
    let consentAccepted: string[] = $state([]);
    let consentConfirmed = $state(false);
    let consentChoicesFor: undefined | ConsentContentTemplate = $state.raw();
    let consentNotice = $state('');
    let isConsentPending = $derived(!!consent && !consentConfirmed);

    let tos: undefined | ToSLatestResponse = $state();
    let tosAcceptCode = $state('');

    let hintProvider = $derived(idpHint ? providers.find(p => p.id === idpHint) : undefined);
    let hasAutoLoggedIn = false;
    let showModalUpdate = $state(false);

    $effect(() => {
        if (
            'Refresh' === loginAction &&
            clientId &&
            clientId.length > 0 &&
            redirectUri &&
            redirectUri.length > 0
        ) {
            // untracked, so that a `consent_required` answer setting `consent` does not send it again
            untrack(onRefresh);
        }
    });

    $effect(() => {
        if (!clientId || !Number.isFinite(clientFaviconUpdated) || clientFaviconUpdated < 0) {
            return;
        }

        const favicon = document.head.querySelector<HTMLLinkElement>('link[rel~="icon"]');
        if (!favicon) {
            return;
        }

        const defaultHref = favicon.href;
        favicon.href = `/auth/v1/clients/${clientId}/favicon?updated=${clientFaviconUpdated}`;

        return () => {
            favicon.href = defaultHref;
        };
    });

    $effect(() => {
        if (emailSuccess) {
            setTimeout(() => {
                emailSuccess = false;
                showReset = false;
                showResetRequest = false;
            }, 3000);
        }
    });

    $effect(() => {
        refPassword?.focus();
    });

    $effect(() => {
        if (loginAction?.startsWith('MfaLogin ')) {
            let mfaUser = loginAction.replace('MfaLogin ', '');
            email = mfaUser;
            existingMfaUser = mfaUser;
        }
    });

    // With a consent block, the `idp_hint` login waits for "Continue", so that optional scopes can
    // be unchecked first.
    $effect(() => {
        if (hintProvider && !consent && !isLoading && !err && !hasAutoLoggedIn) {
            hasAutoLoggedIn = true;
            providerLogin(hintProvider.id);
        }
    });

    $effect(() => {
        if (IS_DEV) {
            // Make sure to create a session manually during dev.
            // In prod, it will be handled automatically during the GET already.
            createSessionDev();
            browserIdDev();
        } else if (csrfToken) {
            saveCsrfToken(csrfToken);
        }
    });

    $effect(() => {
        if (clientUri) {
            clientUriNormalized = normalizeClientUri(clientUri);
        }
    });

    async function createSessionDev() {
        let res = await fetchPost<SessionInfoResponse>('/auth/v1/oidc/session');
        if (res.body?.csrf_token) {
            saveCsrfToken(res.body.csrf_token);
        } else {
            console.error(res.error);
        }
    }

    async function browserIdDev() {
        await fetchPost('/auth/v1/dev/browser_id');
    }

    async function fetchTos() {
        if (!tos) {
            let res = await fetchGet<ToSLatestResponse>('/auth/v1/tos/latest');
            if (res.body) {
                tos = res.body;
            } else if (res.status === 204) {
                console.error('No ToS exists when the user should update');
            }
        }
    }

    function loginConsent(): undefined | LoginConsentData {
        if (!consent || !consentConfirmed) {
            return undefined;
        }
        return { content_hash: consent.content_hash, accepted_scopes: consentAccepted };
    }

    function handleShowReset() {
        err = '';
        showReset = true;
        password = '';
    }

    async function onRefresh() {
        if (!clientId) {
            console.error('clientId is undefined');
            return;
        }
        if (!redirectUri) {
            console.error('redirectUri is undefined');
            return;
        }

        isLoading = true;
        isAutoRefreshing = true;

        const payload: LoginRefreshRequest = {
            client_id: clientId,
            redirect_uri: redirectUri,
            state: stateParam,
            nonce: nonce,
            scopes,
            fwda,
            consent: loginConsent(),
        };
        if (
            challenge &&
            challengeMethod &&
            (challengeMethod === 'plain' || challengeMethod === 'S256')
        ) {
            payload.code_challenge = challenge;
            payload.code_challenge_method = challengeMethod;
        }
        if (resource) {
            payload.resource = resource;
        }

        let res = await fetchPost<undefined | LoginResponse[]>(
            '/auth/v1/oidc/authorize/refresh',
            payload,
        );
        await handleAuthRes(res, true);
    }

    function onPasskeyDiscover() {
        mfaKind = 'webauthn';
        mfaPurpose = 'Discover';
    }

    async function onSubmit(
        form?: HTMLFormElement,
        params?: URLSearchParams,
        residentKeyToken?: string,
    ) {
        if (isLoading) {
            return;
        }
        if (isAtproto) {
            return providerLogin(atprotoId);
        }

        err = '';
        consentNotice = '';

        if (!clientId) {
            console.error('clientId is undefined');
            return;
        }
        if (!redirectUri) {
            console.error('redirectUri is undefined');
            return;
        }

        isLoading = true;

        let pow = (await fetchSolvePow()) || '';

        const payload: LoginRequest = {
            email: email || undefined,
            pow,
            client_id: clientId,
            redirect_uri: redirectUri,
            state: stateParam,
            nonce: nonce,
            scopes,
            resident_key_token: residentKeyToken,
            fwda,
            consent: loginConsent(),
        };
        if (
            challenge &&
            challengeMethod &&
            (challengeMethod === 'plain' || challengeMethod === 'S256')
        ) {
            payload.code_challenge = challenge;
            payload.code_challenge_method = challengeMethod;
        }
        if (resource) {
            payload.resource = resource;
        }

        if (needsPassword && email !== existingMfaUser) {
            if (!password) {
                err = t.authorize.passwordRequired;
                isLoading = false;
                return;
            }
            if (password.length > 256) {
                err = 'max 256';
                isLoading = false;
                return;
            }
            payload.password = password;
        }

        let url = '/auth/v1/oidc/authorize';
        if (IS_DEV) {
            url = '/auth/v1/dev/authorize';
        }

        let res = await fetchPost<undefined | LoginResponse[] | ToSAwaitLoginResponse>(
            url,
            payload,
            'json',
            'noRedirect',
        );
        await handleAuthRes(res);
    }

    async function handleAuthRes(
        res?: IResponse<undefined | LoginResponse[] | ToSAwaitLoginResponse>,
        isRefresh = false,
    ) {
        isLoading = false;
        isAutoRefreshing = false;

        if (!res) {
            console.error('no result in handleAuthRes');
            return;
        }

        if (
            loginAction === 'RefreshConsent' &&
            (res.status === 0 || res.status >= 400) &&
            res.status !== 503 &&
            res.error?.error !== 'consent_required'
        ) {
            // The refresh failed for another reason, the login form is the way on. A busy server
            // keeps the consent view, so that Continue can be retried.
            loginAction = '';
        }

        if (res.status === 202) {
            // -> all good
            let loc = res.headers.get('location');
            if (!loc) {
                console.error('location header missing');
                return;
            }
            window.location.replace(loc);
        } else if (res.status === 200) {
            // -> all good, but needs additional MFA validation
            err = '';
            let body = res.body;
            if (Array.isArray(body) && body.length > 0) {
                // one entry per MFA method the user may choose, all with the same code
                mfaPurpose = { Login: body[0].code };
                let otp = body.find(r => 'active_otps' in r);
                if (otp && 'active_otps' in otp) {
                    activeOtps = otp.active_otps;
                    mfaKind = body.length > 1 ? 'selection' : 'otp';
                } else {
                    mfaKind = 'webauthn';
                }
            } else {
                console.error(
                    'did not receive a proper OtpLoginResponse or WebauthnLoginResponse after HTTP200',
                );
            }
        } else if (res.status === 205) {
            // -> all good, password only account, user needs to update some values
            showModalUpdate = true;
        } else if (res.status === 206) {
            // login successful, but the user needs to accept updated ToS
            let body = res.body as ToSAwaitLoginResponse;
            tosAcceptCode = body.tos_await_code;
            await fetchTos();
        } else if (res.status === 400) {
            if (res.error?.error === 'consent_required') {
                showConsentRequired(res.error.message, isRefresh);
            } else if (res.error?.error === 'PasswordRequired') {
                needsPassword = true;
                emailAfterSubmit = email;
            } else if (res.error?.error === 'InvalidCredentials') {
                err = t.authorize.invalidCredentials;
                showResetRequest = true;
            } else {
                err = res.error?.message || '';
            }
        } else if (res.status === 403) {
            if (res.error?.message.includes('contact your Administrator')) {
                err = t.authorize.clientGroupPrefixForbidden;
            } else if (res.error?.error === 'PasswordRefresh') {
                err = t.authorize.passwordExpired;
            } else {
                // This should really never happen. Forbidden is only returned for g
                // roup prefix mismatch otherwise.
                err = res.error?.message || '';
            }
        } else if (res.status === 406) {
            // 406 -> client forces MFA while the user has none
            err = t.authorize.clientForceMfa;
            clientMfaForce = true;
        } else if (res.status === 429) {
            // 429 -> too many failed logins
            let nbf = res.headers.get('x-retry-not-before');
            if (!nbf) {
                console.error('x-retry-not-before header missing');
                return;
            }
            let notBefore = Number.parseInt(nbf);
            let nbfDate = formatDateFromTs(notBefore);
            let diff = notBefore * 1000 - new Date().getTime();

            tooManyRequests = true;
            err = `${t.authorize.http429} ${nbfDate}`;

            email = '';
            password = '';
            needsPassword = false;

            setTimeout(() => {
                tooManyRequests = false;
                err = '';
            }, diff);
        } else if (res.status === 503) {
            // the server is busy, e.g. fetching the consent content, the credentials stay
            err = t.authorize.busy;
        } else if (res.status === 0 || res.status >= 500) {
            // network or server error -> not a credentials problem
            err = res.error?.message || '';
        } else if (res.status === 401 && res.headers.get('x-session-expired')) {
            // The session of this page timed out. Neither the email nor the password was ever looked
            // at, so this says nothing about the entered credentials - starting the flow again fixes
            // it, and the authorize URL with all its query params is still in the address bar.
            if (!reloadExpiredSession()) {
                // The restart above did not bring a session up - do not loop, show the server message.
                err = res.error?.message || `HTTP ${res.status}`;
                return;
            }
        } else {
            err = res.error?.message || `HTTP ${res.status}`;
        }
    }

    // The consent is missing or the content changed: shows the content the answer carries. The
    // automatic refresh of a valid session continues with the consent block only.
    function showConsentRequired(message: string, isRefresh = false) {
        let sentConsent = !!loginConsent();
        try {
            consent = JSON.parse(message) as ConsentContentTemplate;
        } catch {
            err = message;
            return;
        }
        if (isRefresh && loginAction === 'Refresh') {
            loginAction = 'RefreshConsent';
        } else {
            // a confirmed consent that comes back refused means the content changed meanwhile; the
            // first ask needs no message, the checkbox itself shows what is missing
            consentNotice = sentConsent ? t.authorize.consent.changed : '';
        }
    }

    // Restarts the whole authorize flow when the session of this page is gone. `false` means the
    // restart already happened inside SESSION_EXPIRED_RELOAD_MIN_MS and did not bring a session up,
    // which is the point where the server message shows instead of looping the browser.
    function reloadExpiredSession(): boolean {
        let lastReload = Number.parseInt(sessionStorage.getItem(KEY_SESSION_EXPIRED_RELOAD) ?? '0');
        let now = Date.now();
        if (now - lastReload < SESSION_EXPIRED_RELOAD_MIN_MS) {
            return false;
        }
        sessionStorage.setItem(KEY_SESSION_EXPIRED_RELOAD, `${now}`);
        window.location.reload();
        return true;
    }

    function isProviderAtProto(providerId: string): boolean {
        return providerId === atprotoId;
    }

    function onEmailInput() {
        if (isAtproto) {
            return;
        }

        // this will basically remove the password input again if the user was asked to provide
        // a password and afterward changes his email again
        if (needsPassword && emailAfterSubmit !== email) {
            needsPassword = false;
            password = '';
            err = '';
        }
    }

    function providerLogin(id: string) {
        // make sure to reset input fields to not trigger a failing validation
        email = '';
        password = '';

        if (!clientId) {
            console.error('clientId is undefined');
            return;
        }
        if (!redirectUri) {
            console.error('redirectUri is undefined');
            return;
        }

        isLoading = true;

        let payload: ProviderLoginRequest = {
            email: email || undefined,
            client_id: clientId,
            redirect_uri: redirectUri,
            scopes: scopes,
            state: stateParam,
            nonce: nonce,
            code_challenge: challenge,
            code_challenge_method: challengeMethod,
            resource: resource || undefined,
            provider_id: id,
            pkce_challenge: '',
            pow: '',
            fwda,
            consent: loginConsent(),
            ...(isAtproto && { handle: atprotoHandle }),
        };
        // FORK: the page that comes back from the provider cannot know which application this was
        // for. It needs that to tell the user what is missing, and to send them back after they
        // filled it in.
        try {
            localStorage.setItem(
                'rauthy_login_client',
                JSON.stringify({
                    id: clientId,
                    name: clientName,
                    ret: window.location.pathname + window.location.search,
                }),
            );
        } catch {
            // private mode: the callback page then offers the plain account page
        }
        execProviderLogin(payload).then(res => {
            isLoading = false;
            if (!res) {
                err = '';
            } else if (res.status === 503) {
                err = t.authorize.busy;
            } else if (res.error?.error === 'consent_required') {
                showConsentRequired(res.error.message);
            } else {
                err = res.error?.message || `HTTP ${res.status}`;
            }
        });
    }

    async function onToSCancel() {
        password = '';
        tosAcceptCode = '';
        tos = undefined;
        isLoading = false;
        mfaKind = undefined;
        mfaPurpose = undefined;
    }

    function onMfaError(error: string) {
        let isAttErr =
            error.includes('certification level') ||
            error.includes('key protection') ||
            error.includes('attachment hint');
        if (isAttErr) {
            console.error(error);
            err = t.account.passkeys.missingAttestation;
        } else {
            err = error;
            // The browser found no Resident Key, or the user cancelled. Both look the same here.
            passkeyDiscoverErr = mfaPurpose === 'Discover' ? error : '';
        }

        // If there is any error with the key, the user should start a new login process
        mfaPurpose = undefined;
        mfaKind = undefined;
    }

    function onMfaSuccess(data?: WebauthnAdditionalData | OtpAdditionalData) {
        if (!data) {
            // will be empty if the user needs to update values
            mfaPurpose = undefined;
            mfaKind = undefined;
            showModalUpdate = true;
            return;
        }

        if ('loc' in data) {
            window.location.replace(data.loc as string);
        } else if ('resident_key_token' in data) {
            mfaPurpose = undefined;
            onSubmit(undefined, undefined, data.resident_key_token as string);
        } else if ('tos_await_code' in data) {
            // login successful, but the user needs to accept updated ToS
            tosAcceptCode = data.tos_await_code as string;
            mfaPurpose = undefined;
            mfaKind = undefined;
            fetchTos();
        }
    }

    async function requestReset() {
        if (!email) {
            err = t.authorize.validEmail;
            return;
        }
        err = '';
        isLoading = true;
        let pow = (await fetchSolvePow()) || '';

        let payload: RequestResetRequest = { email, pow };
        // We don't want a redirect for Rauthy directly. Instead, leave it blank,
        // so that the UI after a successful reset will use a relative redirect to
        // the Account dashboard instead.
        if (clientUri && clientId !== 'rauthy') {
            payload.redirect_uri = encodeURI(clientUri);
        }

        let res = await fetchPost('/auth/v1/users/request_reset', payload);
        if (res.error) {
            err = res.error.message;
        } else {
            emailSuccess = true;
        }

        isLoading = false;
    }

    function toggleAtproto() {
        isAtproto = !isAtproto;
    }

    // The idle ticker is what keeps the session of this page alive while somebody reads the ToS,
    // waits for a Passkey ceremony, or simply left the tab open. This page has no session request of
    // its own, so the ticker's first beat is the one that learns the deadline. Its 401 restarts the
    // flow through the same guarded reload as the `x-session-expired` branch in `handleAuthRes`.
    onMount(() => {
        startKeepAlive(() => reloadExpiredSession());
    });

</script>

<svelte:head>
    <title>Login: {clientName || clientId}</title>
</svelte:head>

<Template id={TPL_AUTH_PROVIDERS} bind:value={providers} />
<Template id={TPL_ATPROTO_ID} bind:value={atprotoId} />
<Template id={TPL_CLIENT_NAME} bind:value={clientName} />
<Template id={TPL_CLIENT_URL} bind:value={clientUri} />
<Template id={TPL_CONSENT_CONTENT} bind:value={consent} />
<Template id={TPL_CLIENT_FAVICON_UPDATED} {clientId} bind:value={clientFaviconUpdated} />
<Template id={TPL_CLIENT_LOGO_UPDATED} bind:value={clientLogoUpdated} />
<Template id={TPL_CSRF_TOKEN} bind:value={csrfToken} />
<Template id={TPL_LOGIN_ACTION} bind:value={loginAction} />
<Template id={TPL_IS_REG_OPEN} bind:value={isRegOpen} />
<Template id={TPL_PASSWORD_RESET_LINK_ALWAYS} bind:value={resetLinkAlways} />
<Template id={TPL_PASSKEY_REG_TYPE} bind:value={passkeyRegType} />

{#snippet consentRow()}
    {#if consent}
        <!-- the choices live in this page, so that every place of this row keeps them -->
        <LoginConsent
            {consent}
            clientName={clientName || clientId || ''}
            bind:accepted={consentAccepted}
            bind:confirmed={consentConfirmed}
            bind:choicesFor={consentChoicesFor}
            disabled={isLoading || tooManyRequests}
            notice={consentNotice}
        />
    {/if}
{/snippet}

<Main>
    {#if isAutoRefreshing}
        <Loading global background />
    {/if}
    <ContentCenter>
        <Card.Root class="w-full max-w-sm">
            <Card.Content class="grid grid-cols-[minmax(0,1fr)] gap-5">
                <div class="relative flex flex-col items-center gap-3">
                    {#if clientId}
                        <ClientLogo
                            {clientId}
                            updated={clientLogoUpdated > -1 ? clientLogoUpdated : undefined}
                        />
                    {/if}
                    {#if clientUriNormalized}
                        <a
                            class="text-muted-foreground hover:text-foreground absolute top-0 right-0"
                            href={clientUriNormalized}
                            aria-label="Client Home Page"
                        >
                            <IconHome width="1.4rem" />
                        </a>
                    {/if}
                    <h2 class="text-center text-xl font-semibold">{clientName || clientId}</h2>
                </div>

                {#if mfaPurpose}
                    <!--
                    TODO we could pass in an optional loginCodeExp and make sure
                    it fits inside the exp returned inside the WebauthnRequest later on
                    to output proper logs in case of misconfiguration.
                    Another approach would be to check this in the backend and emit warning logs.
                    -->
                    {#if mfaKind == 'selection'}
                        <MfaSelection
                            {activeOtps}
                            isDisabled={isLoading}
                            onSelect={kind => (mfaKind = kind)}
                            onError={onMfaError}
                        />
                    {:else if mfaKind == 'webauthn'}
                        <WebauthnRequest
                            purpose={mfaPurpose}
                            onSuccess={onMfaSuccess}
                            onError={onMfaError}
                        />
                    {:else if mfaKind == 'otp' && activeOtps}
                        <OtpRequest
                            {activeOtps}
                            purpose={mfaPurpose}
                            onSuccess={onMfaSuccess}
                            onError={onMfaError}
                        />
                    {/if}
                {/if}

                {#if loginAction === 'RefreshConsent' && consent}
                    <!-- the session is still valid, only the consent is missing -->
                    {@render consentRow()}
                    <Button
                        ariaLabel={t.authorize.consent.continue}
                        onclick={onRefresh}
                        isDisabled={isConsentPending}
                        {isLoading}
                        class="w-full"
                    >
                        {t.authorize.consent.continue}
                    </Button>
                {:else if !clientMfaForce}
                    <Form action={authorizeUrl} {onSubmit}>
                        {#if isAtproto}
                            <Input
                                name="handle"
                                bind:value={atprotoHandle}
                                label="Handle / DID"
                                placeholder="Handle / DID"
                                pattern={PATTERN_ATPROTO_ID}
                                disabled={tooManyRequests}
                                required
                            />
                        {:else}
                            <Input
                                typ="email"
                                name="email"
                                bind:value={email}
                                autocomplete="email"
                                label={t.common.email}
                                placeholder={t.common.email}
                                errMsg={t.authorize.validEmail}
                                disabled={tooManyRequests || clientMfaForce || isLoading}
                                onInput={onEmailInput}
                                required
                            />
                        {/if}

                        {#if showPasswordInput}
                            <InputPassword
                                bind:ref={refPassword}
                                name="password"
                                bind:value={password}
                                autocomplete="current-password"
                                label={t.common.password}
                                placeholder={t.common.password}
                                maxLength={1024}
                                disabled={tooManyRequests || clientMfaForce || isLoading}
                                required
                            />
                        {:else}
                            <!-- This only exists to help password managers to trigger an auto-fill  -->
                            <input type="password" hidden aria-hidden="true" style:display="none" />
                        {/if}

                        {#if showResetLink}
                            <div class="-mt-2 flex justify-end">
                                <Button
                                    ariaLabel={t.authorize.passwordForgotten}
                                    invisible
                                    onclick={handleShowReset}
                                >
                                    <span class="text-sm">{t.authorize.passwordForgotten}</span>
                                </Button>
                            </div>
                        {/if}

                        {#if !showReset}
                            {@render consentRow()}
                        {/if}

                        {#if consent && hintProvider && !showReset}
                            <Button
                                ariaLabel={t.authorize.consent.continue}
                                onclick={() => hintProvider && providerLogin(hintProvider.id)}
                                isDisabled={isConsentPending}
                                {isLoading}
                                class="w-full"
                            >
                                {t.authorize.consent.continue}
                            </Button>
                        {/if}

                        {#if !tooManyRequests && !clientMfaForce}
                            {#if showReset && !isAtproto}
                                <Button
                                    ariaLabel={t.authorize.passwordRequest}
                                    onclick={requestReset}
                                    class="w-full"
                                >
                                    {t.authorize.passwordRequest}
                                </Button>
                                <Button
                                    ariaLabel={t.common.cancel}
                                    level={2}
                                    onclick={() => (showReset = false)}
                                    class="w-full"
                                >
                                    {t.common.cancel}
                                </Button>
                            {:else}
                                <Button
                                    type="submit"
                                    ariaLabel={t.authorize.login}
                                    onclick={() => onSubmit()}
                                    isDisabled={(isAtproto ? !atprotoHandle : !email) ||
                                        isConsentPending}
                                    {isLoading}
                                    class="w-full"
                                >
                                    {t.authorize.login}
                                </Button>
                                {#if isAtproto}
                                    <Button
                                        ariaLabel={t.common.cancel}
                                        level={2}
                                        onclick={toggleAtproto}
                                        class="w-full"
                                    >
                                        {t.common.cancel}
                                    </Button>
                                {/if}
                            {/if}
                        {/if}
                    </Form>

                    {#if showRegLink}
                        <a
                            class="text-primary text-center text-sm hover:underline"
                            href={clientUri
                                ? `/auth/v1/users/register?redirect_uri=${clientUri}`
                                : '/auth/v1/users/register'}
                            target="_blank"
                        >
                            {t.authorize.signUp}
                        </a>
                    {/if}
                {/if}

                {#if err}
                    <ErrorAlert>
                        {err}
                        {#if err === passkeyDiscoverErr}
                            <span class="text-muted-foreground mt-1 block">
                                {t.authorize.passkeyNotDiscovered}
                            </span>
                        {/if}
                    </ErrorAlert>
                {/if}

                {#if emailSuccess}
                    <p class="text-primary text-center text-sm" role="status">
                        {t.authorize.emailSentMsg}
                    </p>
                {/if}

                {#if clientMfaForce}
                    <Button
                        ariaLabel="Account"
                        onclick={() => (window.location.href = '/auth/v1/account')}
                        class="w-full"
                    >
                        Account
                    </Button>
                {/if}

                {#if tos}
                    <TosAccept {tos} {tosAcceptCode} onToSAccept={handleAuthRes} {onToSCancel} />
                {/if}

                {#if !showReset && !clientMfaForce && !isAtproto && hasLoginAlternatives && loginAction !== 'RefreshConsent'}
                    <div class="grid gap-2">
                        <div class="flex items-center gap-3">
                            <div class="bg-border h-px flex-1"></div>
                            <span class="text-muted-foreground text-xs">{t.authorize.orLoginWith}</span>
                            <div class="bg-border h-px flex-1"></div>
                        </div>

                        {#if isPasskeyDiscoverable}
                            <Button
                                level={2}
                                ariaLabel={t.authorize.login}
                                onclick={onPasskeyDiscover}
                                isDisabled={isConsentPending}
                                {isLoading}
                                class="w-full"
                            >
                                <IconKey width="1.2rem" />
                                {t.authorize.passkey}
                            </Button>
                        {/if}

                        {#each visibleProviders as provider (provider.id)}
                            <ButtonAuthProvider
                                ariaLabel={`Login: ${provider.name}`}
                                {provider}
                                onclick={isProviderAtProto(provider.id) ? toggleAtproto : providerLogin}
                                isDisabled={isConsentPending}
                                {isLoading}
                            />
                        {/each}
                    </div>
                {/if}

                <Modal bind:showModal={showModalUpdate} strict>
                    <p>{t.authorize.needsUserUpdate}</p>
                    <!-- FORK: the account page is told which client needs which data, and where to go back -->
                    <Button
                        onclick={() =>
                            window.location.replace(
                                `/auth/v1/account?complete_for=${encodeURIComponent(clientId || '')}&client_name=${encodeURIComponent(clientName || '')}&return=${encodeURIComponent(window.location.pathname + window.location.search)}`,
                            )}
                    >
                        {t.authorize.navigateToAccount}
                    </Button>
                </Modal>
            </Card.Content>
        </Card.Root>

        <TopSwitches />
    </ContentCenter>
</Main>
