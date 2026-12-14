<script lang="ts">
    import { MonitorSmartphone, RefreshCw } from '@lucide/svelte';
    import EmptyState from '$lib/EmptyState.svelte';
    import { I18nEn } from '$i18n/common/en';
    import Loading from '$lib/Loading.svelte';
    import Button from '$lib/button/Button.svelte';
    import { useI18n } from '$state/i18n.svelte.js';
    import { fetchGet } from '$api/fetch';
    import type { DeviceResponse } from '$api/types/device.ts';
    import Device from './Device.svelte';

    let {
        userId,
    }: {
        userId: string;
    } = $props();

    let t = useI18n();

    let devices: DeviceResponse[] = $state([]);
    let loading = $state(true);
    let err = $state('');

    $effect(() => {
        fetchDevices();
    });

    async function fetchDevices() {
        loading = true;
        err = '';
        let res = await fetchGet<DeviceResponse[]>(`/auth/v1/users/${userId}/devices`);
        if (res.body) {
            devices = res.body;
        } else {
            err = res.error?.message || 'Error';
        }
        loading = false;
    }
</script>

<div class="grid max-w-2xl gap-3">
    <div class="flex flex-wrap items-center justify-between gap-2">
        <p class="text-muted-foreground text-sm">
            {t?.account.devicesDesc || 'Devices linked to this account'}
        </p>
        <Button ariaLabel={t.common.refresh} level={2} onclick={fetchDevices}>
            <span class="flex items-center gap-1.5">
                <RefreshCw class="size-4 {loading ? 'animate-spin' : ''}" />
                {t.common.refresh}
            </span>
        </Button>
    </div>

    {#if err}
        <p class="text-destructive text-sm" role="alert">{err}</p>
    {:else if loading && devices.length === 0}
        <Loading />
    {:else if devices.length === 0}
        <EmptyState icon={MonitorSmartphone} text={t.account.devicesEmpty ?? I18nEn.account.devicesEmpty ?? ''} />
    {/if}

    {#if userId}
        {#each devices as device, i (device.id)}
            <Device bind:device={devices[i]} {userId} />
        {/each}
    {/if}
</div>
