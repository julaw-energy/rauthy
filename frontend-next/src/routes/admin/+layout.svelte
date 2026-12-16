<script lang="ts">
    import type { Snippet } from 'svelte';
    import { initI18nAdmin, useI18nAdmin } from '$state/i18n_admin.svelte';
    import { brandI18n } from '$lib5/appName.svelte';
    import AdminShell from '$lib5/admin/AdminShell.svelte';

    let { children }: { children: Snippet } = $props();

    // Nothing of the admin UI may render before its translations arrived: the gate below blocks on it.
    const i18nReady = initI18nAdmin().then(() => brandI18n(useI18nAdmin()));
</script>

{#await i18nReady}
    <!-- blocked until the admin i18n bundle arrived, see initI18nAdmin() -->
{:then}
    <AdminShell {children} />
{:catch}
    <div class="flex min-h-dvh flex-col items-center justify-center gap-2 p-4 text-center">
        <h1 class="text-2xl font-bold">Translations unavailable</h1>
        <p class="text-muted-foreground">
            The translations could not be loaded from the server.<br />
            Reload the page to try again.
        </p>
    </div>
{/await}
