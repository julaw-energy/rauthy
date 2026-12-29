<script lang="ts">
    import CopyButton from '$lib/CopyButton.svelte';
    import type { BlacklistedIp } from '$api/types/blacklist.ts';

    // like upstream: clicking the IP copies it
    let { row }: { row: BlacklistedIp } = $props();
</script>

<CopyButton value={row.ip}>
    <span class="font-mono text-sm break-all">{row.ip}</span>
</CopyButton>
