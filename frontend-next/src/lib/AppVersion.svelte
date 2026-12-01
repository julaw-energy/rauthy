<script lang="ts">
    // script from ../frontend/src/lib/AppVersion.svelte (v0.38.0): version plus the `instance_label`
    import { onMount } from 'svelte';
    import { fetchGet } from '$api/fetch';
    import type { AppVersionResponse } from '$api/types/api_version.ts';
    import type { InstanceLabelResponse } from '$api/types/instance_label.ts';

    let version: undefined | AppVersionResponse = $state();
    let instanceLabel: undefined | string = $state();

    onMount(() => {
        fetchVersion();
        fetchInstanceLabel();
    });

    async function fetchVersion() {
        let res = await fetchGet<AppVersionResponse>('/auth/v1/version');
        if (res.body) {
            version = res.body;
        } else {
            console.error(res.error);
        }
    }

    async function fetchInstanceLabel() {
        let res = await fetchGet<InstanceLabelResponse>('/auth/v1/instance_label');
        if (res.body && res.body.label) {
            instanceLabel = res.body.label;
        }
    }
</script>

{#if version}
    <div class="text-muted-foreground text-xs">
        {#if version.update_available}
            <a class="hover:underline" href={version.latest_url} target="_blank" rel="noopener noreferrer">
                v{version.current}{#if instanceLabel}&nbsp;- {instanceLabel}{/if} ⚠️
            </a>
        {:else}
            v{version.current}{#if instanceLabel}&nbsp;- {instanceLabel}{/if}
        {/if}
    </div>
{/if}
