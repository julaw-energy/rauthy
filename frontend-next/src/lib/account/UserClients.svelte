<script lang="ts">
    import { ShieldCheck } from '@lucide/svelte';
    import EntityName from '$lib5/EntityName.svelte';
    import Modal from '$lib5/Modal.svelte';
    import EmptyState from '$lib/EmptyState.svelte';
    import { useI18n } from '$state/i18n.svelte.js';
    import { fetchDelete, fetchGet } from '$api/fetch';
    import type { UserConsentDeleteResponse, UserConsentResponse } from '$api/types/user';
    import Button from '$lib5/button/Button.svelte';
    import ErrorAlert from '$lib/ErrorAlert.svelte';
    import { formatIsoDate } from '$lib5/dateFormat.svelte';
    import { redirectToLogin } from '$utils/helpers';

    interface UserClientResponse {
        client_id: string;
        client_name?: string;
        first_at: number;
        last_at: number;
        scope?: string;
        logins: number;
    }

    let {
        userId,
        description,
        empty,
        revokeDesc,
        revokeAllDesc,
        sessionsWarning = 'You are logged out everywhere as well, this page included.',
        loginState,
    }: {
        userId: string;
        // texts of the context: the account page speaks to the user, the admin page about the user
        description?: string;
        empty?: string;
        revokeDesc?: string;
        revokeAllDesc?: string;
        // since 0.38 a revoke deletes all sessions of the user, the confirmation says so
        sessionsWarning?: string;
        // set when the revoke ends the session of the viewer itself: the next request would fail
        // with a 401, so the viewer is sent to this login instead (upstream `UserConsents`)
        loginState?: 'account' | 'admin';
    } = $props();

    let t = useI18n();

    let clients: UserClientResponse[] = $state([]);
    // Recorded consents. Empty as long as `consent.enable` is off on the server.
    let consents: UserConsentResponse[] = $state([]);
    let loaded = $state(false);
    let err = $state('');
    let revoking = $state(false);
    // the consent the revoke dialog is open for
    let target = $state<UserConsentResponse>();
    let showRevoke = $state(false);
    let showRevokeAll = $state(false);

    $effect(() => {
        load(userId);
    });

    async function load(id: string) {
        let res = await fetchGet<UserClientResponse[]>(`/auth/v1/users/${id}/clients`);
        if (res.body) {
            clients = res.body;
        } else {
            console.error('error fetching connected apps: ' + res.error);
        }
        await loadConsents(id);
        loaded = true;
    }

    async function loadConsents(id: string) {
        let res = await fetchGet<UserConsentResponse[]>(`/auth/v1/users/${id}/consents`);
        if (res.body) {
            // `rauthy` is this page's own sign-in, not a connected app (the API leaves it out too)
            consents = res.body.filter(c => c.client_id !== 'rauthy');
        } else {
            // the list is a bonus, the page works without it
            consents = [];
        }
    }

    const consentKey = (c: UserConsentResponse) => JSON.stringify([c.client_id, c.resource ?? null]);

    // an app that has a consent but no login record still has to be listed, so it can be revoked
    let orphanConsents = $derived(
        consents.filter(c => !clients.some(cl => cl.client_id === c.client_id)),
    );

    // a revoke removes the refresh tokens of the app and all sessions: the dialog asks first
    function confirmRevoke(c: UserConsentResponse) {
        err = '';
        target = c;
        showRevoke = true;
    }

    async function revoke(c: UserConsentResponse) {
        revoking = true;
        err = '';
        let params = new URLSearchParams({ client_id: c.client_id });
        if (c.resource) {
            params.set('resource', c.resource);
        }
        let res = await fetchDelete<UserConsentDeleteResponse>(
            `/auth/v1/users/${userId}/consents?${params}`,
        );
        if (res.error) {
            err = res.error.message;
        } else if (loginState) {
            // the revoke deleted the viewer's own sessions
            redirectToLogin(loginState);
            return;
        } else {
            showRevoke = false;
            await loadConsents(userId);
        }
        revoking = false;
    }

    async function revokeAll() {
        revoking = true;
        err = '';
        let res = await fetchDelete(`/auth/v1/users/${userId}/consents/all`);
        if (res.error) {
            err = res.error.message;
        } else if (loginState) {
            redirectToLogin(loginState);
            return;
        } else {
            showRevokeAll = false;
            await loadConsents(userId);
        }
        revoking = false;
    }

    function fmt(ts: number) {
        let d = new Date(ts * 1000);
        let p = (n: number) => String(n).padStart(2, '0');
        let iso = `${d.getFullYear()}-${p(d.getMonth() + 1)}-${p(d.getDate())}`;
        return `${formatIsoDate(iso)} ${p(d.getHours())}:${p(d.getMinutes())}`;
    }
</script>

{#snippet timestamp(ts: number)}
    <time datetime={new Date(ts * 1000).toISOString()} title={`${new Date(ts * 1000).toISOString()} (UTC)`}>{fmt(ts)}</time>
{/snippet}

{#snippet consentBlock(list: UserConsentResponse[])}
    {#each list as c (consentKey(c))}
        <div class="bg-muted/40 grid gap-1.5 rounded-lg border px-3 py-2 text-sm">
            <div class="text-muted-foreground grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">
                {#if c.resource}
                    <span>{t.account.privacy.resource}</span>
                    <span class="text-foreground font-mono break-all">{c.resource}</span>
                {/if}
                <span>{t.account.privacy.scopes}</span>
                <span class="text-foreground font-mono break-all">{c.scopes.join(' ')}</span>
                <span>{t.account.privacy.granted}</span>
                <span class="text-foreground">{@render timestamp(c.created)}</span>
                <span>{t.account.privacy.updated}</span>
                <span class="text-foreground">{@render timestamp(c.updated)}</span>
                {#if c.user_agent}
                    <span>{t.account.privacy.userAgent}</span>
                    <span class="text-foreground break-all">{c.user_agent}</span>
                {/if}
            </div>
            <div class="flex flex-wrap items-center gap-2">
                <Button level={-2} onclick={() => confirmRevoke(c)}>{t.account.privacy.revoke}</Button>
            </div>
        </div>
    {/each}
{/snippet}

<div class="mx-auto grid w-full max-w-3xl gap-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
        <p class="text-muted-foreground text-sm">{description ?? t.account.connectedAppsDesc}</p>
        {#if consents.length > 0}
            <Button level={-2} onclick={() => ((err = ''), (showRevokeAll = true))}>
                {t.account.privacy.revokeAll}
            </Button>
        {/if}
    </div>

    {#each clients as c (c.client_id)}
        <div class="grid gap-2 rounded-xl border p-3 text-sm">
            <div class="flex flex-wrap items-baseline justify-between gap-x-3">
                <span class="font-semibold">{c.client_name || c.client_id}</span>
                {#if c.client_name}
                    <span class="text-muted-foreground font-mono text-xs">{c.client_id}</span>
                {/if}
            </div>
            <div class="text-muted-foreground grid grid-cols-[auto_1fr] gap-x-3 gap-y-0.5">
                <span>{t.account.lastAccess}</span><span class="text-foreground">{fmt(c.last_at)}</span>
                <span>{t.account.firstAccess}</span><span class="text-foreground">{fmt(c.first_at)}</span>
                <span>{t.account.logins}</span><span class="text-foreground">{c.logins}</span>
            </div>
            {#if c.scope}
                <div class="flex flex-wrap gap-1">
                    {#each c.scope.split(/[\s,]+/).filter(Boolean) as s (s)}
                        <span class="bg-muted rounded-md px-1.5 py-0.5 font-mono text-xs">{s}</span>
                    {/each}
                </div>
            {/if}
            {@render consentBlock(consents.filter(x => x.client_id === c.client_id))}
        </div>
    {:else}
        {#if loaded && orphanConsents.length === 0}
            <EmptyState icon={ShieldCheck} text={empty ?? t.account.privacy.noConnectedApps} />
        {/if}
    {/each}

    {#each orphanConsents as c (consentKey(c))}
        <div class="grid gap-2 rounded-xl border p-3 text-sm">
            <span class="font-semibold">{c.client_name || c.client_id}</span>
            {@render consentBlock([c])}
        </div>
    {/each}

    <ErrorAlert {err} />
</div>

<Modal bind:showModal={showRevoke} ariaLabel={t.account.privacy.revoke} strict>
    {#if target}
        <h3 class="text-lg font-semibold">{t.account.privacy.revoke}</h3>
        <EntityName name={target.client_name || target.client_id} />
        <p class="text-muted-foreground text-sm">{revokeDesc ?? t.account.privacy.revokeDesc}</p>
        <p class="text-destructive text-sm font-semibold">{sessionsWarning}</p>
        <ErrorAlert {err} />
        <div class="flex flex-wrap justify-end gap-2">
            <Button level={3} isDisabled={revoking} onclick={() => (showRevoke = false)}>{t.common.cancel}</Button>
            <Button level={-1} isLoading={revoking} onclick={() => target && revoke(target)}>
                {t.account.privacy.revoke}
            </Button>
        </div>
    {/if}
</Modal>

<Modal bind:showModal={showRevokeAll} ariaLabel={t.account.privacy.revokeAll}>
    <h3 class="text-lg font-semibold">{t.account.privacy.revokeAll}?</h3>
    <p class="text-muted-foreground text-sm">{revokeAllDesc ?? t.account.privacy.revokeAllDesc}</p>
    <p class="text-destructive text-sm">{sessionsWarning}</p>
    <ErrorAlert {err} />
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (showRevokeAll = false)}>{t.common.cancel}</Button>
        <Button level={-1} isLoading={revoking} onclick={revokeAll}>{t.account.privacy.revokeAll}</Button>
    </div>
</Modal>
