<script lang="ts">
    import { tx } from '$lib/text';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import AppVersion from '$lib5/AppVersion.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte.js';
    import { useTrigger } from '$lib/state/callback.svelte';
    import { BookOpen, Braces, ExternalLink, Info } from '@lucide/svelte';
    import { brand } from '$lib/appName.svelte';

    let ta = useI18nAdmin();

    let ref: undefined | HTMLAnchorElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => ref?.focus());

    // the book is served by Rauthy itself
    const DOCS_URL = '/auth/v1/book/';
    const API_URL = '/auth/v1/docs/';
    // the texts are written with the product name, show the name this service is branded with
    // (the shared i18n may already carry the brand name, and "Accounts's" reads wrong)
    const named = (text: string) =>
        text
            .replace(/\bRauthy\b/g, () => brand.name)
            .replace(`${brand.name}'s`, () => (brand.name.endsWith('s') ? `${brand.name}'` : `${brand.name}'s`));
</script>

<ContentAdmin>
    <div class="grid max-w-2xl gap-4">
        <h1 class="text-2xl font-bold tracking-tight">{ta.common.about}</h1>

        <section class="bg-card grid gap-2 rounded-xl border p-5">
            <h2 class="font-semibold">{brand.name}</h2>
            <AppVersion />
            <p class="text-muted-foreground text-sm">{tx('poweredByRauthy')}</p>
            <p class="text-muted-foreground text-sm">
                {ta.docs.source}:
                <a class="text-primary hover:underline" href="https://github.com/sebadob/rauthy" target="_blank" rel="noreferrer">GitHub</a>
            </p>
        </section>

        <h2 class="-mb-1 font-semibold">{ta.nav.docs}</h2>

        <div class="grid gap-3 sm:grid-cols-2">
            <a
                bind:this={ref}
                href={API_URL}
                target="_blank"
                rel="noreferrer"
                class="bg-card hover:bg-accent grid content-start gap-2 rounded-xl border p-5 transition-colors"
            >
                <Braces class="text-primary size-6" />
                <span class="flex items-center gap-1.5 font-semibold">
                    API reference <ExternalLink class="text-muted-foreground size-3.5" />
                </span>
                <span class="text-muted-foreground text-sm">
                    {named(ta.docs.openapi)} Scalar API reference.
                </span>
            </a>

            <a
                href={DOCS_URL}
                target="_blank"
                rel="noreferrer"
                class="bg-card hover:bg-accent grid content-start gap-2 rounded-xl border p-5 transition-colors"
            >
                <BookOpen class="text-primary size-6" />
                <span class="flex items-center gap-1.5 font-semibold">
                    Documentation <ExternalLink class="text-muted-foreground size-3.5" />
                </span>
                <span class="text-muted-foreground text-sm">
                    {named(ta.docs.book)} Rauthy Book.
                </span>
            </a>
        </div>

        <p class="text-muted-foreground flex items-start gap-2 text-sm">
            <Info class="mt-0.5 size-4 shrink-0" />
            <span><b>{ta.common.note}:</b> {ta.docs.openapiNote}</span>
        </p>
    </div>
</ContentAdmin>
