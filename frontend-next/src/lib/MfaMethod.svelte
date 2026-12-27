<script lang="ts">
    import type { Snippet } from 'svelte';
    import { LoaderCircle } from '@lucide/svelte';
    import FormSection from '$lib5/FormSection.svelte';

    // One MFA method (passkeys, one-time passwords) as a titled section, like upstream's `MfaMethod`:
    // the actions sit in the header, and the section shows its own loading, error and empty state.
    let {
        title,
        empty,
        loading,
        error,
        actions,
        children,
    }: {
        title: string;
        empty?: string;
        loading: boolean;
        error?: string;
        actions?: Snippet;
        children?: Snippet;
    } = $props();
</script>

<FormSection {title} {actions}>
    <div class="grid gap-3 text-sm" aria-busy={loading}>
        {#if loading}
            <LoaderCircle class="text-muted-foreground size-5 animate-spin" aria-hidden="true" />
        {:else if error}
            <p class="text-destructive" role="alert">{error}</p>
        {:else if empty}
            <p class="text-muted-foreground">{empty}</p>
        {/if}
        {@render children?.()}
    </div>
</FormSection>
