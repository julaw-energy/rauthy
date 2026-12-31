<script lang="ts">
    import { valueRules } from '$lib/valueRules';
    import Msg from '$lib5/Msg.svelte';
    import AddFooter from '$lib5/form/AddFooter.svelte';
    import Button from '$lib5/button/Button.svelte';
    import Input from '$lib5/form/Input.svelte';
    import {
        PATTERN_CLIENT_ID_NEW,
        PATTERN_CLIENT_NAME,
    } from '$utils/patterns';
    import Form from '$lib5/form/Form.svelte';
    import { fetchPost, fetchPut } from '$api/fetch';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import type {
        ClientResponse,
        NewClientRequest,
        UpdateClientRequest,
    } from '$api/types/clients.ts';
    import InputSelect from '$lib5/form/InputSelect.svelte';
    import InfoNote from '$lib5/InfoNote.svelte';
    import InputCheckbox from '$lib5/form/InputCheckbox.svelte';
    import InputTags from '$lib5/form/InputTags.svelte';
    import {
        invalidPostLogoutRedirectUrisMsg,
        invalidRedirectUrisMsg,
    } from '$utils/redirectUri';

    let {
        clients,
        onSave,
    }: {
        clients: ClientResponse[];
        onSave: (id: string, another?: boolean) => void;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    let ref: undefined | HTMLInputElement = $state();
    let err = $state('');

    let id = $state('');
    let name = $state('');
    let confidential = $state(true);
    let redirectURIs: string[] = $state([]);
    let postLogoutRedirectURIs: string[] = $state([]);

    $effect(() => {
        requestAnimationFrame(() => {
            ref?.focus();
        });
    });

    let another = $state(false);

    // Optional: start from the settings of an existing client. Only the values that usually
    // stay the same are copied (flows, algorithms, lifetimes, scopes, MFA, claims, ...).
    // Everything tied to the application itself (URLs, origins, contacts, SCIM, the secret)
    // is NOT copied; the source's values are only shown as hints next to the empty fields.
    let copyFromId = $state('');
    let source = $derived(clients.find(c => c.id === copyFromId));
    let copyItems = $derived(
        clients.map(c => ({ value: c.id, label: c.name ? `${c.name} (${c.id})` : c.id })),
    );

    function updateFromSource(src: ClientResponse): UpdateClientRequest {
        return {
            name: name || undefined,
            enabled: true,
            confidential,
            redirect_uris: redirectURIs,
            post_logout_redirect_uris:
                postLogoutRedirectURIs.length > 0 ? postLogoutRedirectURIs : undefined,
            flows_enabled: src.flows_enabled as UpdateClientRequest['flows_enabled'],
            access_token_alg: src.access_token_alg,
            id_token_alg: src.id_token_alg,
            auth_code_lifetime: src.auth_code_lifetime,
            access_token_lifetime: src.access_token_lifetime,
            scopes: src.scopes,
            default_scopes: src.default_scopes,
            challenges: src.challenges as UpdateClientRequest['challenges'],
            force_mfa: src.force_mfa,
            restrict_group_prefix: src.restrict_group_prefix,
            claims: src.claims,
            claims_at_root: src.claims_at_root,
            consent: src.consent,
            actor_same_client: src.actor_same_client,
        };
    }

    async function onSubmit(form: HTMLFormElement, params: URLSearchParams) {
        if (clients.find(c => c.id === id)) {
            err = ta.common.nameExistsAlready;
            return;
        }
        let redirectURIsErr =
            invalidRedirectUrisMsg(redirectURIs, ta.validation.redirectUri) ||
            invalidPostLogoutRedirectUrisMsg(postLogoutRedirectURIs, ta.validation.redirectUri);
        if (redirectURIsErr) {
            err = redirectURIsErr;
            return;
        }
        err = '';

        let payload: NewClientRequest = {
            id,
            name: name || undefined,
            confidential,
            redirect_uris: redirectURIs,
            post_logout_redirect_uris:
                postLogoutRedirectURIs.length > 0 ? postLogoutRedirectURIs : undefined,
        };
        let res = await fetchPost<ClientResponse>(form.action, payload);
        if (res.body && source) {
            let upd = await fetchPut(`/auth/v1/clients/${res.body.id}`, updateFromSource(source));
            if (upd.error) {
                err = `The client was created, but copying the settings failed: ${upd.error.message}`;
                return;
            }
        }
        if (res.body) {
            onSave(res.body.id, another);
        } else {
            err = res.error?.message || 'Error';
        }
    }
</script>

<div class="grid gap-4">
    <Form action="/auth/v1/clients" {onSubmit}>
        {#if clients.length > 0}
            <InputSelect bind:value={copyFromId} label="Copy settings from" items={copyItems} searchable />
            {#if source}
                <InfoNote>
                    <b>Copied:</b> flows, token settings, scopes, MFA and claims.<br />
                    <b>Not copied:</b> redirect URIs, origins, contacts, SCIM and the secret. Set
                    these for the new client.
                </InfoNote>
            {/if}
        {/if}
        <Input
            bind:ref
            bind:value={id}
            autocomplete="off"
            label="Client ID"
            placeholder="Client ID"
            required
            pattern={PATTERN_CLIENT_ID_NEW}
        />
        <Input
            bind:value={name}
            autocomplete="off"
            label={ta.clients.name}
            placeholder={ta.clients.name}
            pattern={PATTERN_CLIENT_NAME}
        />

        <InputCheckbox ariaLabel={ta.clients.confidential} bind:checked={confidential}>
            {ta.clients.confidential}
        </InputCheckbox>

        <p class="text-muted-foreground text-sm">{@html ta.clients.descUri}</p>
        <InputTags {...valueRules.redirectUri(ta)}
            bind:values={redirectURIs}
            label="Redirect URIs"
        />
        {#if source && source.redirect_uris.length > 0}
            <InfoNote>
                <b>{source.name || source.id} uses:</b>
                <span class="font-mono text-xs">{source.redirect_uris.join(', ')}</span>
            </InfoNote>
        {/if}
        <InputTags {...valueRules.postLogoutUri(ta)}
            bind:values={postLogoutRedirectURIs}
            label="Post Logout Redirect URIs"
        />
        {#if source && source.post_logout_redirect_uris?.length}
            <InfoNote>
                <b>{source.name || source.id} uses:</b>
                <span class="font-mono text-xs">
                    {source.post_logout_redirect_uris.join(', ')}
                </span>
            </InfoNote>
        {/if}

        <AddFooter bind:another {err} />
    </Form>
</div>
