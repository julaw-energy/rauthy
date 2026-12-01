<script lang="ts">
    import type { ConsentContentTemplate, ConsentScope } from '$api/templates/ConsentContent.ts';
    import { useI18n } from '$state/i18n.svelte';
    import InputCheckbox from '$lib5/form/InputCheckbox.svelte';
    import Button from '$lib5/button/Button.svelte';
    import Modal from '$lib5/Modal.svelte';

    let {
        consent,
        clientName,
        accepted = $bindable(),
        confirmed = $bindable(),
        choicesFor = $bindable(),
        disabled,
        notice,
    }: {
        consent: ConsentContentTemplate;
        clientName: string;
        accepted: string[];
        confirmed: boolean;
        // the content the choices in `accepted` and `confirmed` were made for
        choicesFor: undefined | ConsentContentTemplate;
        disabled?: boolean;
        // shown with this row instead of among the errors of the page, which sit far below it
        notice?: string;
    } = $props();

    let t = useI18n();

    // built-in descriptions of the standard scopes for the `local` source
    let builtin: Record<string, string> = $derived(t.authorize.consent.scopes);
    let detailsScope: undefined | string = $state();
    let showModal = $state(false);
    let closeModal: undefined | (() => void) = $state();
    let refLink: undefined | HTMLButtonElement = $state();

    // "I consent to the [transmission of my data]": the part in brackets opens the full content
    let label = $derived.by(() => {
        let m = /^(.*)\[(.+)\](.*)$/s.exec(t.authorize.consent.agree);
        return m
            ? { before: m[1], link: m[2], after: m[3], full: m[1] + m[2] + m[3] }
            : {
                  before: '',
                  link: t.authorize.consent.agree,
                  after: '',
                  full: t.authorize.consent.agree,
              };
    });

    // A new content, e.g. after a `consent_required` answer, needs a new confirmation. The choices
    // live with the page, so that they stay when this row is shown at another place of it.
    $effect(() => {
        if (choicesFor !== consent) {
            accepted = consent.scopes
                .map(s => s.name)
                .filter(
                    s => consent.default_scopes.includes(s) || consent.granted_scopes.includes(s),
                );
            confirmed = false;
            detailsScope = undefined;
            choicesFor = consent;
        }
    });

    function setScope(name: string, checked: boolean) {
        accepted = consent.scopes
            .map(s => s.name)
            .filter(s => (s === name ? checked : accepted.includes(s)));
    }

    // A remote description may contain HTML. Only its text is shown: an inert document from the
    // DOMParser neither runs scripts nor loads anything. The text of scripts and styles is dropped,
    // and a line break and every block end become a newline, which `pre-line` shows.
    function details(scope: ConsentScope): null | string {
        if (consent.source !== 'remote') {
            return builtin[scope.name] ?? null;
        }
        if (!scope.description) {
            return null;
        }
        let body = new DOMParser().parseFromString(scope.description, 'text/html').body;
        body.querySelectorAll('script, style, template').forEach(n => n.remove());
        body.querySelectorAll('br').forEach(n => n.replaceWith('\n'));
        body.querySelectorAll(
            'address, article, aside, blockquote, dd, div, dl, dt, figcaption, figure, footer, h1, h2, h3, h4, h5, h6, header, hr, li, main, nav, ol, p, pre, section, table, tr, ul',
        ).forEach(n => n.append('\n'));
        return body.textContent.replace(/\s*\n\s*/g, '\n').trim() || null;
    }

    function toggleDetails(scope: ConsentScope) {
        detailsScope = detailsScope === scope.name ? undefined : scope.name;
    }

    // a click on the link inside the label opens the content, it does not toggle the checkbox
    function openModal(ev: Event) {
        ev.preventDefault();
        ev.stopPropagation();
        showModal = true;
    }
</script>

<!-- ported from ../frontend/src/lib/LoginConsent.svelte (v0.38.0): script verbatim, shadcn markup -->

{#if notice}
    <p class="text-destructive text-sm" role="status">{notice}</p>
{/if}

<!-- the login waits for this box, so an unchecked one is marked as what's missing, not as an error
     message somewhere else on the page -->
<div
    class="rounded-md border px-3 py-2 text-sm {!confirmed && !disabled
        ? 'border-destructive/60 bg-destructive/5'
        : 'border-border'}"
>
    <InputCheckbox ariaLabel={label.full} bind:checked={confirmed} {disabled}>
        {label.before}<button
            type="button"
            class="text-primary underline underline-offset-2 hover:no-underline"
            aria-haspopup="dialog"
            bind:this={refLink}
            onclick={openModal}>{label.link}</button
        >{label.after}
    </InputCheckbox>
</div>

<Modal
    bind:showModal
    bind:closeModal
    ariaLabel={t.authorize.consent.title}
    onClose={() => refLink?.focus()}
>
    <div class="grid gap-3">
        <h3 class="text-lg font-semibold">{t.authorize.consent.title}</h3>
        <!-- the client asks, `name` is the one of the consent source, i.e. of the resource -->
        <p class="text-sm">
            {(consent.name ? t.authorize.consent.introResource : t.authorize.consent.intro).replace(
                /\{\{ (CLIENT|RESOURCE) \}\}/g,
                (_, key) => (key === 'CLIENT' ? clientName : (consent.name ?? '')),
            )}
        </p>
        {#if consent.intro}
            <p class="text-muted-foreground text-sm whitespace-pre-line">{consent.intro}</p>
        {/if}

        <ul class="grid gap-2">
            {#each consent.scopes as scope (scope.name)}
                {@const isDefault = consent.default_scopes.includes(scope.name)}
                {@const desc = details(scope)}
                <li class="rounded-md border px-3 py-2">
                    <!-- a default is always included: only its checkbox is locked, its text stays -->
                    <div class="flex items-start justify-between gap-2">
                        <InputCheckbox
                            ariaLabel={scope.title || scope.name}
                            bind:checked={
                                () => accepted.includes(scope.name), v => setScope(scope.name, v)
                            }
                            disabled={isDefault || disabled}
                        >
                            <span class={scope.warning ? 'text-destructive font-medium' : ''}>
                                {scope.title || scope.name}
                            </span>
                            {#if isDefault}
                                <span class="text-muted-foreground text-xs">
                                    ({t.authorize.consent.required})
                                </span>
                            {/if}
                        </InputCheckbox>
                        {#if desc}
                            <button
                                type="button"
                                class="text-primary shrink-0 text-xs hover:underline"
                                aria-expanded={detailsScope === scope.name}
                                onclick={() => toggleDetails(scope)}
                            >
                                {t.authorize.consent.details}
                            </button>
                        {/if}
                    </div>
                    {#if scope.warning}
                        <p class="text-destructive mt-1 text-xs">{t.authorize.consent.warning}</p>
                    {/if}
                    {#if detailsScope === scope.name && desc}
                        <p class="text-muted-foreground mt-1 text-xs whitespace-pre-line">{desc}</p>
                    {/if}
                </li>
            {/each}
        </ul>

        {#if consent.terms_url}
            <a
                class="text-primary text-sm hover:underline"
                href={consent.terms_url}
                target="_blank"
                rel="noopener noreferrer"
            >
                {t.authorize.consent.terms}
            </a>
        {/if}

        <div class="flex justify-end">
            <Button level={2} onclick={() => closeModal?.()}>{t.common.close}</Button>
        </div>
    </div>
</Modal>
