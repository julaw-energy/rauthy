<script lang="ts">
    import type { Snippet } from 'svelte';
    import NavSub from '$lib5/nav/NavSub.svelte';
    import NavLinkSub from '$lib5/nav/NavLinkSub.svelte';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useTrigger } from '$lib/state/callback.svelte';
    import { MediaQuery } from 'svelte/reactivity';
    import { fitWindow } from '$lib/fitWindow';
    import { page } from '$app/state';
    import { rememberScroll } from '$lib/state/navMemory';

    let { children }: { children: Snippet } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();

    // side by side: the window holds the page, the sub menu stays and only the settings scroll
    const wideView = new MediaQuery('(min-width: 768px)');

    let refA: undefined | HTMLAnchorElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => refA?.focus());
</script>

<svelte:head>
    <title>Rauthy Config</title>
</svelte:head>

<div class="flex flex-col gap-4 md:flex-row" {@attach wideView.current ? fitWindow('height') : undefined}>
    <NavSub>
        <NavLinkSub bind:ref={refA} href="/auth/v1/admin/config/general">General</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/user_fields">User fields</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/new_users">New users</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/lifetimes">Sessions &amp; tokens</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/policy">
            {t.passwordPolicy.passwordPolicy}
        </NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/jwks">JWKS</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/argon2">Password Hashing</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/email">Email (SMTP)</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/channels">Channels</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/templates">Message templates</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/encryption">{ta.docs.encryption}</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/backups">{ta.backup.title ?? 'Backups'}</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/tos">{ta.tos.tos}</NavLinkSub>
        <NavLinkSub href="/auth/v1/admin/config/static">Static settings</NavLinkSub>
    </NavSub>

    <div class="relative min-w-0 flex-1 md:min-h-0 md:overflow-y-auto md:pr-2" {@attach rememberScroll(() => `config:${page.url.pathname}`)}>
        <ContentAdmin>
            {@render children()}
        </ContentAdmin>
    </div>
</div>
