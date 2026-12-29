<script lang="ts">
    // The name of the thing a dialog is about (what is deleted, revoked, ...), set apart from the sentence around it.
    let { name, mono = false }: { name: string; mono?: boolean } = $props();
</script>

<p class="bg-muted/60 border-primary/40 rounded-md border-l-4 px-3 py-2 text-sm font-semibold break-all {mono ? 'font-mono' : ''}">
    {name}
</p>
