<script lang="ts">
    import { tx } from '$lib/text';
    // ported from ../frontend/src/lib/admin/users/AssignedUsers.svelte (v0.38.0). Changes: our search
    // bar instead of upstream's pagination, and a group is removed with our compare-and-swap
    // `DELETE /users/{id}/groups/{group}` instead of a PATCH of the user's whole group list.
    import { fetchDelete, fetchGet, fetchPatch } from '$api/fetch';
    import type { PatchOp } from '$api/types/generic.ts';
    import type { UserResponse, UserResponseSimple } from '$api/types/user.ts';
    import Button from '$lib5/button/Button.svelte';
    import { ChevronLeft, ChevronRight, ExternalLink, UserMinus } from '@lucide/svelte';
    import Modal from '$lib5/Modal.svelte';
    import EntityName from '$lib5/EntityName.svelte';
    import { Info } from '@lucide/svelte';
    import { formatDateFromTs } from '$lib5/dateFormat.svelte';
    import * as Select from '$lib/components/ui/select';
    import { Button as UiButton } from '$lib/components/ui/button';
    import { PAGE_SIZE_DEFAULT } from '$lib5/pagination/props';
    import SearchBar from '$lib5/search_bar/SearchBar.svelte';
    import UserPicture from '$lib5/UserPicture.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useSession } from '$state/session.svelte';

    // Groups / roles for which the removal was already confirmed once in this page session. UI only: a reload
    // or a new login asks again.
    const confirmed = new Set<string>();

    let {
        name,
        usersUrl,
        patchKey,
        canDelete,
        msgEmpty,
        msgRemove,
    }: {
        // the group / role name every listed user is assigned to
        name: string;
        // endpoint returning all users that are assigned to `name`
        usersUrl: string;
        // the user field a remove operation modifies
        patchKey: 'groups' | 'roles';
        canDelete: boolean;
        msgEmpty: string;
        msgRemove: string;
    } = $props();

    let t = useI18n();
    let ta = useI18nAdmin();
    let session = useSession('admin');

    let err = $state('');
    let pending: undefined | UserResponseSimple = $state();
    let showConfirm = $state(false);
    let users: UserResponseSimple[] = $state([]);
    let loaded = $state(false);
    let searchValue = $state('');

    // one row is open at a time; its details are read on the first opening and kept
    let openId: undefined | string = $state();
    let details: Record<string, { user?: UserResponse; err?: string }> = $state({});

    // everything the user record holds, except internal ids; optional values only when set
    function detailRows(u: UserResponse): [string, string][] {
        const v = u.user_values;
        const ts = (x?: number) => (x ? formatDateFromTs(x) : '');
        const rows: [string, string | undefined][] = [
            ['E-Mail', u.email],
            ['Name', [u.given_name, u.family_name].filter(Boolean).join(' ')],
            ['Preferred username', v?.preferred_username],
            ['Enabled', u.enabled ? 'Yes' : 'No'],
            ['E-Mail verified', u.email_verified ? 'Yes' : 'No'],
            ['Account type', String(u.account_type)],
            ['Language', u.language],
            ['Created', ts(u.created_at)],
            ['Last login', ts(u.last_login) || '-'],
            ['Last failed login', ts(u.last_failed_login)],
            ['Failed login attempts', u.failed_login_attempts ? String(u.failed_login_attempts) : ''],
            ['Password expires', ts(u.password_expires)],
            ['User expires', ts(u.user_expires)],
            ['Auth provider', u.auth_provider_id],
            ['Federation UID', u.federation_uid],
            ['Birthdate', v?.birthdate],
            ['Gender', v?.gender],
            ['Phone', v?.phone],
            ['Street', v?.street],
            ['ZIP', v?.zip],
            ['City', v?.city],
            ['Country', v?.country],
            ['Timezone', v?.tz],
            ['Groups', u.groups?.join(', ') || '-'],
            ['Roles', u.roles.join(', ') || '-'],
        ];
        return rows.filter((r): r is [string, string] => !!r[1]);
    }

    async function toggle(userId: string) {
        if (openId === userId) {
            openId = undefined;
            return;
        }
        openId = userId;
        if (details[userId]?.user) {
            return;
        }
        let res = await fetchGet<UserResponse>(`/auth/v1/users/${userId}`);
        details[userId] = res.body ? { user: res.body } : { err: res.error?.message || 'Error' };
    }

    let usersFiltered = $derived.by(() => {
        let search = searchValue.toLowerCase();
        if (!search) {
            return users;
        }
        return users.filter(u =>
            [u.email, u.id, u.given_name, u.family_name].some(v =>
                v?.toLowerCase().includes(search),
            ),
        );
    });

    const PAGE_SIZES = [10, 20, 50, 100];
    let pageSize = $state<number>(PAGE_SIZE_DEFAULT);
    let page = $state(1);
    let pages = $derived(Math.max(1, Math.ceil(usersFiltered.length / pageSize)));
    let usersPage = $derived(usersFiltered.slice((Math.min(page, pages) - 1) * pageSize, Math.min(page, pages) * pageSize));

    // a new search or another group / role starts on the first page
    $effect(() => {
        searchValue;
        usersUrl;
        page = 1;
    });

    $effect(() => {
        // runs on mount and whenever another group / role is selected
        let url = usersUrl;
        err = '';
        users = [];
        loaded = false;
        openId = undefined;
        details = {};
        void fetchUsers(url);
    });

    async function fetchUsers(url: string) {
        let res = await fetchGet<UserResponseSimple[]>(url);
        if (url !== usersUrl) {
            // a late answer for a previously selected id must not overwrite the current list
            return;
        }
        loaded = true;
        if (res.body) {
            users = res.body.toSorted((a, b) => a.email.localeCompare(b.email));
        } else {
            err = res.error?.message || 'Error';
        }
    }

    function fallbackCharacters(user: UserResponseSimple) {
        let chars = user.given_name ? user.given_name[0] : user.email[0];
        if (user.family_name) {
            chars += user.family_name[0];
        }
        return chars;
    }

    // the first removal for this group / role asks, the following ones for the same group / role do not
    function askRemove(user: UserResponseSimple) {
        if (confirmed.has(`${patchKey}:${name}`)) {
            void onRemove(user.id);
            return;
        }
        pending = user;
        showConfirm = true;
    }

    async function confirmRemove() {
        if (!pending) return;
        confirmed.add(`${patchKey}:${name}`);
        showConfirm = false;
        await onRemove(pending.id);
        pending = undefined;
    }

    async function onRemove(userId: string) {
        const assignment = name;
        const url = usersUrl;
        err = '';

        if (patchKey === 'groups') {
            // FORK: one group out of the set, compared and swapped on the server
            let res = await fetchDelete(
                `/auth/v1/users/${userId}/groups/${encodeURIComponent(assignment)}`,
            );
            if (res.error) {
                err = res.error.message;
            } else {
                await fetchUsers(url);
            }
            return;
        }

        // roles: the list only holds the minified `UserResponseSimple`, but a PATCH operates on the
        // whole set, so the user's current roles are read from the backend first
        let resUser = await fetchGet<UserResponse>(`/auth/v1/users/${userId}`);
        if (!resUser.body) {
            err = resUser.error?.message || 'Error';
            return;
        }

        let current = resUser.body.roles;
        let remaining = current.filter(v => v !== assignment);

        // anti-lockout: an admin must not strip the `rauthy_admin` role from its own account
        if (
            session.get()?.user_id === userId &&
            current.includes('rauthy_admin') &&
            !remaining.includes('rauthy_admin')
        ) {
            err = `${ta.users.antiLockout.rule}: ${ta.users.antiLockout.rauthyAdmin}`;
            return;
        }

        // same PATCH payload shape the user details tab builds: an emptied set is `del`-eted
        let payload: PatchOp = { put: [], del: [] };
        if (remaining.length > 0) {
            payload.put.push({ key: patchKey, value: remaining });
        } else {
            payload.del.push(patchKey);
        }

        let res = await fetchPatch(`/auth/v1/users/${userId}`, payload);
        if (res.error) {
            err = res.error.message;
        } else {
            await fetchUsers(url);
        }
    }
</script>

<div class="grid gap-3">
    {#if users.length > 0}
        <SearchBar bind:value={searchValue} />
    {/if}

    {#if err}
        <ErrorAlert {err} />
    {/if}

    {#if loaded && users.length === 0 && !err}
        <p class="text-muted-foreground text-sm">{msgEmpty}</p>
    {/if}

    <ul class="divide-y rounded-lg border">
        {#each usersPage as user (user.id)}
            <li>
                <div class="flex items-center gap-1 px-3 py-2">
                    <button
                        type="button"
                        class="hover:bg-muted/50 -mx-1 flex min-w-0 flex-1 items-center gap-3 rounded-md px-1 py-0.5 text-left"
                        aria-expanded={openId === user.id}
                        aria-controls={`assigned-${user.id}`}
                        onclick={() => toggle(user.id)}
                    >
                        <ChevronRight class={`text-muted-foreground size-4 shrink-0 transition-transform ${openId === user.id ? 'rotate-90' : ''}`} />
                        <UserPicture
                            userId={user.id}
                            pictureId={user.picture_id}
                            fallbackCharacters={fallbackCharacters(user)}
                            size="small"
                            disableUpload
                        />
                        <span class="min-w-0 flex-1">
                            <span class="block truncate text-sm font-medium">
                                {[user.given_name, user.family_name].filter(Boolean).join(' ') || user.email}
                            </span>
                            {#if [user.given_name, user.family_name].some(Boolean)}
                                <span class="text-muted-foreground block truncate text-xs">{user.email}</span>
                            {/if}
                            <span class="text-muted-foreground block truncate font-mono text-xs">{user.id}</span>
                        </span>
                    </button>
                    <UiButton
                        size="icon-sm"
                        variant="ghost"
                        href={`/auth/v1/admin/users?uid=${user.id}`}
                        aria-label={`Open ${user.email} in Users`}
                        title="Open in Users"
                    >
                        <ExternalLink class="size-4" />
                    </UiButton>
                    {#if canDelete}
                        <UiButton
                            size="icon-sm"
                            variant="ghost"
                            aria-label={`${msgRemove}: ${user.email}`}
                            title={`${msgRemove}: ${user.email}`}
                            onclick={() => askRemove(user)}
                        >
                            <UserMinus class="size-4" />
                        </UiButton>
                    {/if}
                </div>
                {#if openId === user.id}
                    {@const d = details[user.id]}
                    <div id={`assigned-${user.id}`} class="pr-4 pb-3 pl-10 text-sm sm:pl-[5.25rem]">
                        {#if d?.user}
                            <dl class="grid grid-cols-[auto_1fr] gap-x-4 gap-y-1">
                                {#each detailRows(d.user) as [label, value] (label)}
                                    <dt class="text-muted-foreground">{label}</dt>
                                    <dd class="min-w-0 font-medium break-words">{value}</dd>
                                {/each}
                            </dl>
                        {:else if d?.err}
                            <ErrorAlert err={d.err} />
                        {:else}
                            <span class="text-muted-foreground">Loading...</span>
                        {/if}
                    </div>
                {/if}
            </li>
        {/each}
    </ul>

    {#if users.length > 0}
        <div class="flex items-center gap-1 border-t pt-2 text-sm">
            <UiButton size="icon-sm" variant="ghost" aria-label={tx('previousPage')} title={tx('previousPage')} disabled={page <= 1} onclick={() => (page = Math.min(page, pages) - 1)}>
                <ChevronLeft class="size-4" />
            </UiButton>
            <span class="whitespace-nowrap tabular-nums">{Math.min(page, pages)} / {pages}</span>
            <UiButton size="icon-sm" variant="ghost" aria-label={tx('nextPage')} title={tx('nextPage')} disabled={page >= pages} onclick={() => (page = Math.min(page, pages) + 1)}>
                <ChevronRight class="size-4" />
            </UiButton>
            <Select.Root type="single" value={String(pageSize)} onValueChange={v => { pageSize = Number(v); page = 1; }}>
                <Select.Trigger size="sm" class="ml-auto w-fit" aria-label={tx('entriesPerPage')} title={tx('entriesPerPage')}>
                    {pageSize}
                </Select.Trigger>
                <Select.Content>
                    {#each PAGE_SIZES as size (size)}
                        <Select.Item value={String(size)} label={String(size)}>{size}</Select.Item>
                    {/each}
                </Select.Content>
            </Select.Root>
            <span class="text-muted-foreground whitespace-nowrap">{tx('total', { n: usersFiltered.length })}</span>
        </div>
    {/if}
</div>

<Modal bind:showModal={showConfirm} ariaLabel={msgRemove} class="max-w-[calc(100vw-3rem)] sm:max-w-md">
    <h3 class="pr-6 text-base leading-snug font-semibold sm:text-lg">{msgRemove}</h3>
    <p class="text-sm">
        {patchKey === 'groups' ? tx('removeMemberGroup', { name }) : tx('removeMemberRole', { name })}
        {patchKey === 'groups' ? tx('removeKeepGroup') : tx('removeKeepRole')}
    </p>
    {#if pending}
        <EntityName name={pending.email} mono />
    {/if}
    <p class="text-muted-foreground flex items-start gap-2 text-sm">
        <Info class="mt-0.5 size-4 shrink-0" />
        <span>
            {patchKey === 'groups' ? tx('removeNoAskGroup') : tx('removeNoAskRole')}
        </span>
    </p>
    <div class="flex flex-wrap justify-end gap-2">
        <Button level={3} onclick={() => (showConfirm = false)}>{t.common.cancel}</Button>
        <Button level={-1} onclick={confirmRemove}>{msgRemove}</Button>
    </div>
</Modal>
