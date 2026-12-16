<script lang="ts">
    import type { Snippet } from 'svelte';
    import { initI18nAdmin, useI18nAdmin } from '$state/i18n_admin.svelte';
    import { brandI18n } from '$lib5/appName.svelte';
    import AdminShell from '$lib5/admin/AdminShell.svelte';
    import { useSession } from '$state/session.svelte';

    let { children }: { children: Snippet } = $props();

    // The session is asked for exactly once, here. Every component that calls `useSession` while it is still
    // unknown asks again, and each 401 starts its own login redirect with its own PKCE verifier: the verifier that
    // is kept then does not belong to the login that wins, and the token request fails with `invalid_grant`.
    const session = useSession('admin');
    // Nothing of the admin UI may render before its translations arrived: the gate below blocks on it.
    const i18nReady = initI18nAdmin().then(() => brandI18n(useI18nAdmin()));
</script>

{#await i18nReady}
    <!-- blocked until the admin i18n bundle arrived, see initI18nAdmin() -->
{:then}
    {#if session.get()}
        <AdminShell {children} />
    {/if}
{:catch}
    <div class="flex min-h-dvh flex-col items-center justify-center gap-2 p-4 text-center">
        <h1 class="text-2xl font-bold">Translations unavailable</h1>
        <p class="text-muted-foreground">
            The translations could not be loaded from the server.<br />
            Reload the page to try again.
        </p>
    </div>
{/await}
