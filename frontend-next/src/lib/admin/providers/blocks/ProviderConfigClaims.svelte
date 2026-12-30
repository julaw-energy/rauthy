<script lang="ts">
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { PATTERN_CLAIM_VALUE, PATTERN_JSON_PATH } from '$utils/patterns';
    import Input from '$lib/form/Input.svelte';
    import JsonPathDesc from '$lib/admin/providers/JsonPathDesc.svelte';

    // Admin / MFA claim mapping, the same two titled groups as upstream.
    let {
        adminClaimPath = $bindable(),
        adminClaimValue = $bindable(),
        mfaClaimPath = $bindable(),
        mfaClaimValue = $bindable(),
        inputWidth,
    }: {
        adminClaimPath: undefined | string;
        adminClaimValue: undefined | string;
        mfaClaimPath: undefined | string;
        mfaClaimValue: undefined | string;
        inputWidth: string;
    } = $props();

    let ta = useI18nAdmin();
</script>

<div class="grid gap-4">
    <p class="text-muted-foreground text-sm">{ta.providers.config.jsonPath.p1}</p>
    <JsonPathDesc />

    <fieldset class="grid gap-3 rounded-lg border p-3">
        <legend class="px-1 text-sm font-semibold">{ta.providers.config.sections.adminMapping}</legend>
        <p class="text-muted-foreground text-sm">{ta.providers.config.mapUser}</p>
        <div class="grid gap-4 sm:grid-cols-2">
            <Input
                bind:value={adminClaimPath}
                autocomplete="off"
                label={ta.providers.config.pathAdminClaim}
                placeholder="$.roles.*"
                pattern={PATTERN_JSON_PATH}
            />
            <Input
                bind:value={adminClaimValue}
                autocomplete="off"
                label={ta.providers.config.valueAdminClaim}
                placeholder="rauthy_admin"
                pattern={PATTERN_CLAIM_VALUE}
                required={!!adminClaimPath}
            />
        </div>
    </fieldset>

    <fieldset class="grid gap-3 rounded-lg border p-3">
        <legend class="px-1 text-sm font-semibold">{ta.providers.config.sections.mfaMapping}</legend>
        <p class="text-muted-foreground text-sm">{ta.providers.config.mapMfa}</p>
        <div class="grid gap-4 sm:grid-cols-2">
            <Input
                bind:value={mfaClaimPath}
                autocomplete="off"
                label={ta.providers.config.pathMfaClaim}
                placeholder="$.amr.*"
                pattern={PATTERN_JSON_PATH}
            />
            <Input
                bind:value={mfaClaimValue}
                autocomplete="off"
                label={ta.providers.config.valueMfaClaim}
                placeholder="mfa"
                pattern={PATTERN_CLAIM_VALUE}
                required={!!mfaClaimPath}
            />
        </div>
    </fieldset>
</div>
