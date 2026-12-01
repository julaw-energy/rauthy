<script lang="ts">
    import { useI18nAdmin } from '$state/i18n_admin.svelte';

    let ta = useI18nAdmin();
</script>

<!-- v0.38.0: a collapsed help with the reduced JSONPath grammar and the value sigils (p7, p8) -->
<details class="bg-muted/40 rounded-xl border p-3 text-sm">
    <summary class="cursor-pointer font-medium">
        {ta.providers.config.sections?.claimHelp ?? 'JSONPath syntax and examples'}
    </summary>
    <div class="text-muted-foreground mt-2 grid gap-2">
        <p>{@html ta.providers.config.jsonPath.p2}</p>
        <ul class="list-disc space-y-1 ps-5">
            <li>{@html ta.providers.config.jsonPath.p3}</li>
            <li>{@html ta.providers.config.jsonPath.p4}</li>
            <li>{@html ta.providers.config.jsonPath.p5}</li>
            <li>{@html ta.providers.config.jsonPath.p6}</li>
            <li>{@html ta.providers.config.jsonPath.p7}</li>
            <li>{@html ta.providers.config.jsonPath.p8}</li>
        </ul>
    </div>
</details>
