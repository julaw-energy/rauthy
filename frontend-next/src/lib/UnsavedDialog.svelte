<script lang="ts">
    import { beforeNavigate, goto } from '$app/navigation';
    import Modal from '$lib/Modal.svelte';
    import Button from '$lib/button/Button.svelte';
    import { discard, guard, hasUnsaved, pending } from '$lib/unsaved.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';

    let t = useI18n();
    let ta = useI18nAdmin();

    // leaving the page, by a link in the sidebar or by closing the browser tab
    beforeNavigate(nav => {
        if (!hasUnsaved()) return;
        if (nav.type === 'leave') {
            nav.cancel();
            return;
        }
        const to = nav.to?.url;
        // the same page only changes the query param of the selected entry, which is guarded itself
        if (!to || to.pathname === nav.from?.url.pathname) return;
        nav.cancel();
        guard(() => goto(to));
    });
</script>

<!-- created only when asked, so it lands on top of an open detail sheet -->
{#if pending.run}
    <Modal bind:showModal={() => true, v => !v && (pending.run = undefined)} ariaLabel={ta.common.unsavedChanges}>
        <h3 class="text-lg font-semibold">{ta.common.unsavedChanges}</h3>
        <p class="text-muted-foreground text-sm">{ta.common.unsavedChangesDesc}</p>
        <div class="flex flex-wrap justify-end gap-2">
            <Button level={3} onclick={() => (pending.run = undefined)}>{t.common.cancel}</Button>
            <Button level={-1} onclick={discard}>{ta.common.discard}</Button>
        </div>
    </Modal>
{/if}
