<script lang="ts">
    import { type Snippet } from 'svelte';
    import { Plus } from '@lucide/svelte';
    import Button from '$lib5/button/Button.svelte';
    import Modal from '$lib5/Modal.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';

    let {
        alignRight,
        level = 2,
        closeModal = $bindable(),
        onClose,
        ref = $bindable(),
        fullHeight,
        children,
        class: className,
    }: {
        alignRight?: boolean;
        level?: number;
        closeModal?: undefined | (() => void);
        onClose?: () => void;
        ref?: undefined | HTMLButtonElement;
        fullHeight?: boolean;
        children: Snippet;
        class?: string;
    } = $props();

    let ta = useI18nAdmin();
    let showModal = $state(false);
</script>

<div class:ml-auto={alignRight}>
    <Button bind:ref {level} class={className} onclick={() => (showModal = true)}>
        <Plus class="size-4" />
        {ta.common.addNew}
    </Button>
    <Modal bind:showModal bind:closeModal {onClose} {fullHeight}>
        {@render children()}
    </Modal>
</div>
