<script lang="ts">
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { PATTERN_CLIENT_NAME, PATTERN_SCOPE_SPACE, PATTERN_URI } from '$utils/patterns';
    import Input from '$lib/form/Input.svelte';
    import InputPassword from '$lib/form/InputPassword.svelte';
    import InputCheckbox from '$lib/form/InputCheckbox.svelte';
    import { slide } from 'svelte/transition';
    import type { Snippet } from 'svelte';

    let {
        scope = $bindable(),
        name = $bindable(),

        clientId = $bindable(),
        clientSecret = $bindable(),
        clientSecretBasic = $bindable(),
        clientSecretPost = $bindable(),


        usePKCE,
        inputWidth,
        clientControls,
    }: {
        scope: string;
        name: string;

        clientId: string;
        clientSecret: undefined | string;
        clientSecretBasic: boolean;
        clientSecretPost: boolean;


        usePKCE: boolean;
        inputWidth: string;
        /** extra switches in the token authentication group, e.g. PKCE */
        clientControls?: Snippet;
    } = $props();

    let ta = useI18nAdmin();
</script>

<div class="grid gap-4">
    <Input
        bind:value={name}
        autocomplete="off"
        label={ta.providers.config.clientName}
        placeholder={ta.providers.config.clientName}
        description={ta.providers.config.descClientName}
        required
        pattern={PATTERN_CLIENT_NAME}
        width={inputWidth}
    />
    <Input
        bind:value={scope}
        autocomplete="off"
        label="Scope"
        placeholder="openid profile email"
        description={ta.providers.config.descScope}
        required
        pattern={PATTERN_SCOPE_SPACE}
        width={inputWidth}
    />
    <Input
        bind:value={clientId}
        autocomplete="off"
        label="Client ID"
        placeholder="Client ID"
        description={ta.providers.config.descClientId}
        required
        pattern={PATTERN_URI}
        width={inputWidth}
    />
    <InputPassword
        bind:value={clientSecret}
        autocomplete="off"
        label="Client Secret"
        placeholder="Client Secret"
        description={ta.providers.config.descClientSecret}
        maxLength={256}
        errMsg={ta.providers.config.errConfidential}
        required={!usePKCE}
        width={inputWidth}
    />

    <h4 class="text-sm font-semibold">{ta.providers.config.sections.tokenAuth}</h4>
    <div class="flex flex-wrap gap-x-8 gap-y-3">
        {@render clientControls?.()}
        <InputCheckbox ariaLabel="client_secret_basic" bind:checked={clientSecretBasic}>
            client_secret_basic
        </InputCheckbox>
        <InputCheckbox ariaLabel="client_secret_post" bind:checked={clientSecretPost}>
            client_secret_post
        </InputCheckbox>
    </div>
    <p class="text-muted-foreground text-sm">{@html ta.providers.config.descAuthMethod}</p>
    {#if !usePKCE && !clientSecretBasic && !clientSecretPost}
        <p class="text-destructive text-sm" transition:slide={{ duration: 150 }}>
            {ta.providers.config.errNoAuthMethod}
        </p>
    {/if}
</div>
