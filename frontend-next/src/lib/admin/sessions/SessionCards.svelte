<script lang="ts">
    import { tx } from '$lib/text';
    // The sessions as cards, for phones: the table needs sideways scrolling there. One card per session with the
    // state, the user, last seen and IP, and an arrow that opens the rest, like upstream's list.
    import { ChevronLeft, ChevronRight } from '@lucide/svelte';
    import type { SessionResponse } from '$api/types/session.ts';
    import { formatDateFromTs } from '$lib5/dateFormat.svelte';
    import { fetchDelete } from '$api/fetch';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { Button as UiButton } from '$lib/components/ui/button';
    import { Badge } from '$lib/components/ui/badge';
    import { chipClass } from '$lib/chip';
    import DeleteAction from '$lib5/admin/DeleteAction.svelte';
    import LabeledValue from '$lib5/LabeledValue.svelte';
    import CheckIcon from '$lib5/CheckIcon.svelte';

    let {
        sessions,
        canDelete,
        paging,
        onDeleted,
    }: {
        sessions: SessionResponse[];
        canDelete: boolean;
        /** set when the server pages */
        paging?: { page: number; pageSize: number; total: number; fetching: boolean; go: (pageIndex: number) => void };
        onDeleted: () => void;
    } = $props();

    let ta = useI18nAdmin();

    let open: undefined | string = $state();
    let pages = $derived(paging ? Math.max(1, Math.ceil(paging.total / paging.pageSize)) : 1);
</script>

<div class="grid gap-2">
    {#if sessions.length === 0}
        <p class="text-muted-foreground px-1 text-sm">—</p>
    {/if}
    <ul class="grid gap-2">
        {#each sessions as s (s.id)}
            <li class="rounded-xl border">
                <div class="flex items-start gap-1 p-2">
                    <button
                        type="button"
                        class="hover:bg-muted/50 flex min-w-0 flex-1 items-start gap-2 rounded-md p-1 text-left"
                        aria-expanded={open === s.id}
                        onclick={() => (open = open === s.id ? undefined : s.id)}
                    >
                        <ChevronRight class="text-muted-foreground mt-0.5 size-4 shrink-0 transition-transform {open === s.id ? 'rotate-90' : ''}" />
                        <span class="grid min-w-0 flex-1 gap-0.5">
                            <span class="flex items-center gap-2">
                                <Badge variant="secondary" class={chipClass}>{s.state}</Badge>
                                {#if s.remote_ip}
                                    <span class="text-muted-foreground font-mono text-xs">{s.remote_ip}</span>
                                {/if}
                            </span>
                            <span class="truncate font-mono text-xs">{s.user_id ?? '-'}</span>
                            <span class="text-muted-foreground text-xs">{ta.options.lastSeen}: {formatDateFromTs(s.last_seen)}</span>
                        </span>
                    </button>
                    {#if canDelete}
                        <DeleteAction
                            iconOnly
                            title="The user will be logged out of this session."
                            name={s.id}
                            run={async () => {
                                let res = await fetchDelete(`/auth/v1/sessions/id/${s.id}`);
                                return res.error?.message;
                            }}
                            onDone={onDeleted}
                        />
                    {/if}
                </div>
                {#if open === s.id}
                    <div class="grid gap-3 border-t p-3 sm:grid-cols-2">
                        <LabeledValue label={tx('lblSessionId')} mono copyToClip={s.id}>{s.id}</LabeledValue>
                        <LabeledValue label={tx('lblUserId')} mono>{s.user_id ?? '-'}</LabeledValue>
                        <LabeledValue label={ta.options.expires}>{formatDateFromTs(s.exp)}</LabeledValue>
                        <LabeledValue label={ta.options.lastSeen}>{formatDateFromTs(s.last_seen)}</LabeledValue>
                        <LabeledValue label="IP">{s.remote_ip ?? '-'}</LabeledValue>
                        <LabeledValue label="MFA"><CheckIcon checked={s.is_mfa} /></LabeledValue>
                    </div>
                {/if}
            </li>
        {/each}
    </ul>

    {#if paging}
        <div class="flex items-center justify-between gap-2 text-sm">
            <UiButton size="icon-sm" variant="ghost" aria-label={tx('previousPage')} title={tx('previousPage')} disabled={paging.page <= 1 || paging.fetching} onclick={() => paging.go(paging.page - 2)}>
                <ChevronLeft class="size-4" />
            </UiButton>
            <span class="tabular-nums">{paging.page} / {pages}</span>
            <UiButton size="icon-sm" variant="ghost" aria-label={tx('nextPage')} title={tx('nextPage')} disabled={paging.page >= pages || paging.fetching} onclick={() => paging.go(paging.page)}>
                <ChevronRight class="size-4" />
            </UiButton>
            <span class="text-muted-foreground">{tx('total', { n: paging.total })}</span>
        </div>
    {/if}
</div>
