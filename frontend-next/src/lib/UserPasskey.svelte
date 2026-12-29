<script lang="ts">
    import type { PasskeyResponse } from '$api/types/webauthn.ts';
    import { Trash2 } from '@lucide/svelte';
    import { formatDateFromTs } from '$lib5/dateFormat.svelte';
    import IconFingerprint from '$icons/IconFingerprint.svelte';
    import Tooltip from '$lib5/Tooltip.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import IconKey from '$icons/IconKey.svelte';
    import IconCheckBadge from '$icons/IconCheckBadge.svelte';

    let {
        passkey,
        showDelete,
        onDelete,
    }: {
        passkey: PasskeyResponse;
        showDelete: boolean;
        onDelete: (name: string) => void;
    } = $props();

    let t = useI18n();
</script>

<div class="bg-card flex flex-wrap items-center justify-between gap-3 rounded-xl border p-3 text-sm">
    <div class="grid min-w-0 gap-2">
        <div class="flex items-center gap-1.5">
            <h4 class="font-semibold break-all">{passkey.name}</h4>
            {#if passkey.user_verified}
                <Tooltip text={t.account.userVerifiedTooltip}>
                    <IconFingerprint width="1rem" color="var(--primary)" />
                </Tooltip>
            {/if}
            {#if passkey.resident_key}
                <Tooltip text={t.account.residentKeyTooltip}>
                    <IconKey width="1rem" color="var(--primary)" />
                </Tooltip>
            {/if}
            {#if passkey.aaguid}
                <Tooltip text={`${t.account.aaguidTooltip}: ${passkey.description}`}>
                    <IconCheckBadge width="1rem" color="var(--primary)" />
                </Tooltip>
            {/if}
        </div>
        <dl class="flex flex-wrap gap-x-6 gap-y-1">
            <div>
                <dt class="text-muted-foreground">{t.mfa.registered}</dt>
                <dd class="font-mono font-medium">{formatDateFromTs(passkey.registered)}</dd>
            </div>
            <div>
                <dt class="text-muted-foreground">{t.mfa.lastUsed}</dt>
                <dd class="font-mono font-medium">
                    {passkey.last_used ? formatDateFromTs(passkey.last_used) : t.common.never}
                </dd>
            </div>
        </dl>
    </div>

    {#if showDelete}
        <Button level={-3} onclick={() => onDelete(passkey.name)}>
            <span class="flex items-center gap-1.5"><Trash2 class="size-4" />{t.common.delete}</span>
        </Button>
    {/if}
</div>
