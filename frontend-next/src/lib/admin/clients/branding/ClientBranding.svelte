<script lang="ts">
    import { editGuard } from '$lib/unsaved.svelte';
    import Msg from '$lib5/Msg.svelte';
    import type { ClientResponse } from '$api/types/clients.ts';
    import { fetchDelete, fetchPost, fetchPut } from '$api/fetch';
    import type { ThemeRequestResponse } from '$api/types/themes.ts';
    import Form from '$lib5/form/Form.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import Input from '$lib5/form/Input.svelte';
    import { PATTERN_CSS_VALUE_LOOSE } from '$utils/patterns';
    import BrandingMode from '$lib5/admin/clients/branding/BrandingMode.svelte';
    import { genKey } from '$utils/helpers';
    import InputFile from '$lib5/form/InputFile.svelte';
    import IconCheck from '$icons/IconCheck.svelte';
    import FormSection from '$lib5/FormSection.svelte';
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import Modal from '$lib5/Modal.svelte';
    import Tabs from '$lib5/tabs/Tabs.svelte';
    import BrandingPreview from '$lib5/admin/clients/branding/BrandingPreview.svelte';

    let {
        client,
    }: {
        client: ClientResponse;
    } = $props();

    const inputWidth = '13rem';

    let t = useI18n();
    let ta = useI18nAdmin();

    let success = $state(false);
    let err = $state('');
    let theme: ThemeRequestResponse | undefined = $state();
    let branding = ta.clients.branding;
    // the theme editor and the preview show one mode at a time
    const modes = [branding.light, branding.dark];
    let mode = $state(modes[0]);
    let isLight = $derived(mode === modes[0]);
    let showReset = $state(false);

    let logoKey = $state(genKey());
    let logoUrl = $derived(`/auth/v1/clients/${client.id}/logo?${logoKey}`);
    let faviconKey = $state(genKey());
    let faviconLoaded = $state(false);
    let faviconUrl = $derived(`/auth/v1/clients/${client.id}/favicon?${faviconKey}`);
    let url = $derived(`/auth/v1/theme/${client.id}`);

    $effect(() => {
        fetchTheme();
    });

    async function fetchTheme() {
        let res = await fetchPost<ThemeRequestResponse>(url);
        if (res.body) {
            theme = res.body;
        } else {
            err = res.error?.message || 'Error';
        }
    }

    const edits = editGuard(() => theme, { dom: true });

    async function onSubmit(form: HTMLFormElement, params: URLSearchParams) {
        if (!theme) {
            console.error('theme is undefined');
            return;
        }

        let payload = theme;
        // this could be `rauthy` the default has been used before
        payload.client_id = client.id;

        let res = await fetchPut(url, payload);
        if (res.error) {
            err = res.error.message;
        } else {
            edits.reset();
            success = true;
            setTimeout(() => {
                success = false;
            }, 2000);
        }
    }

    async function reset() {
        showReset = false;
        let res = await fetchDelete(url);
        if (res.error) {
            err = res.error.message;
        } else {
            await fetchDelete(`/auth/v1/clients/${client.id}/logo`);
            await fetchDelete(`/auth/v1/clients/${client.id}/favicon`);

            await fetchTheme();
            edits.reset();
            logoKey = genKey();
            faviconLoaded = false;
            faviconKey = genKey();
            success = true;
            setTimeout(() => {
                success = false;
            }, 2000);
        }
    }

    async function onUploadSuccess() {
        logoKey = genKey();
    }

    async function onLogoDelete() {
        let res = await fetchDelete(`/auth/v1/clients/${client.id}/logo`);
        return res.error?.message;
    }

    async function onFaviconDelete() {
        let res = await fetchDelete(`/auth/v1/clients/${client.id}/favicon`);
        return res.error?.message;
    }

    function onFaviconUploadSuccess() {
        faviconLoaded = false;
        faviconKey = genKey();
    }
</script>

<div class="grid gap-4">
    <!-- like upstream: logo and favicon are uploaded at once, apart from the theme form -->
    <FormSection title={branding.assets} desc={branding.assetsImmediate}>
        <div class="grid gap-4 sm:grid-cols-2">
            <div class="grid min-w-0 content-start gap-2">
                <p class="text-sm font-medium">{branding.logo}</p>
                <InputFile
                    method="PUT"
                    url={`/auth/v1/clients/${client.id}/logo`}
                    fileName="logo"
                    width="100%"
                    onSuccess={onUploadSuccess}
                />
                <div>
                    <DeleteAction
                        title={`${t.common.delete} · ${branding.logo}`}
                        name={client.id}
                        run={onLogoDelete}
                        onDone={onUploadSuccess}
                    />
                </div>
            </div>
            <div class="grid min-w-0 content-start gap-2">
                <p class="text-sm font-medium">{branding.faviconUpload}</p>
                <div class="flex items-center gap-2">
                    {#key faviconKey}
                        <img
                            class="size-8 object-contain {faviconLoaded ? '' : 'hidden'}"
                            src={faviconUrl}
                            alt={branding.faviconPreviewAlt}
                            onload={() => (faviconLoaded = true)}
                            onerror={() => (faviconLoaded = false)}
                        />
                    {/key}
                    <InputFile
                        method="PUT"
                        url={`/auth/v1/clients/${client.id}/favicon`}
                        fileName="favicon"
                        width="100%"
                        onSuccess={onFaviconUploadSuccess}
                    />
                </div>
                <div>
                    <DeleteAction
                        title={`${t.common.delete} · ${branding.faviconUpload}`}
                        name={client.id}
                        run={onFaviconDelete}
                        onDone={onFaviconUploadSuccess}
                    />
                </div>
            </div>
        </div>
    </FormSection>

    <div class="contents" {@attach edits.watch}>
        <Form action={url} {onSubmit}>
            {#if theme}
                <div class="grid gap-4 xl:grid-cols-[minmax(0,1fr)_22rem]">
                    <div class="grid min-w-0 content-start gap-4">
                        <FormSection title={branding.theme} desc={branding.descVariables}>
                            <Input
                                label="--border-radius"
                                placeholder="--border-radius"
                                errMsg={ta.validation.css}
                                width={inputWidth}
                                bind:value={theme.border_radius}
                                required
                                pattern={PATTERN_CSS_VALUE_LOOSE}
                            />
                            <Tabs tabs={modes} bind:selected={mode} center />
                            {#if isLight}
                                <BrandingMode bind:values={theme.light} />
                            {:else}
                                <BrandingMode bind:values={theme.dark} />
                            {/if}
                        </FormSection>
                    </div>

                    <div class="grid min-w-0 content-start gap-4 xl:sticky xl:top-0">
                        <FormSection title={branding.preview}>
                            {#key logoKey}
                                <BrandingPreview
                                    {logoUrl}
                                    borderRadius={theme.border_radius}
                                    theme={isLight ? theme.light : theme.dark}
                                    typ={isLight ? 'light' : 'dark'}
                                />
                            {/key}
                        </FormSection>
                    </div>
                </div>

                <div class="mt-4 flex flex-wrap items-center gap-2">
                    {#if edits.dirty}
                        <Button type="submit">{t.common.save}</Button>
                    {/if}
                    <Button level={-2} onclick={() => (showReset = true)}>{branding.resetTheme}</Button>
                    <Msg {success} {err} />
                </div>
            {/if}
        </Form>
    </div>
</div>

<Modal bind:showModal={showReset} ariaLabel={branding.resetTheme}>
    <h3 class="text-lg font-semibold">{branding.resetTheme}</h3>
    <p class="text-muted-foreground text-sm">{branding.resetThemeConfirm}</p>
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (showReset = false)}>{t.common.cancel}</Button>
        <Button level={-1} onclick={reset}>{branding.resetTheme}</Button>
    </div>
</Modal>
