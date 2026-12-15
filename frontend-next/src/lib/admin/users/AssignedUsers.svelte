<script lang="ts">
    // ported from ../frontend/src/lib/admin/users/AssignedUsers.svelte (v0.38.0). Changes: our search
    // bar instead of upstream's pagination, and a group is removed with our compare-and-swap
    // `DELETE /users/{id}/groups/{group}` instead of a PATCH of the user's whole group list.
    import { fetchDelete, fetchGet, fetchPatch } from '$api/fetch';
    import type { PatchOp } from '$api/types/generic.ts';
    import type { UserResponse, UserResponseSimple } from '$api/types/user.ts';
    import Button from '$lib5/button/Button.svelte';
    import IconTrash from '$icons/IconTrash.svelte';
    import { ChevronLeft, ChevronRight } from '@lucide/svelte';
    import * as Select from '$lib/components/ui/select';
    import { Button as UiButton } from '$lib/components/ui/button';
    import { PAGE_SIZE_DEFAULT } from '$lib5/pagination/props';
    import SearchBar from '$lib5/search_bar/SearchBar.svelte';
    import UserPicture from '$lib5/UserPicture.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useSession } from '$state/session.svelte';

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

    let ta = useI18nAdmin();
    let session = useSession('admin');

    let err = $state('');
    let users: UserResponseSimple[] = $state([]);
    let loaded = $state(false);
    let searchValue = $state('');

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
            <li class="flex items-center gap-3 px-3 py-2">
                <UserPicture
                    userId={user.id}
                    pictureId={user.picture_id}
                    fallbackCharacters={fallbackCharacters(user)}
                    size="small"
                    disableUpload
                />
                <a
                    class="min-w-0 flex-1 hover:underline"
                    href={`/auth/v1/admin/users?uid=${user.id}`}
                >
                    <span class="block truncate text-sm font-medium">
                        {[user.given_name, user.family_name].filter(Boolean).join(' ') || user.email}
                    </span>
                    {#if [user.given_name, user.family_name].some(Boolean)}
                        <span class="text-muted-foreground block truncate text-xs">{user.email}</span>
                    {/if}
                    <span class="text-muted-foreground block truncate font-mono text-xs">{user.id}</span>
                </a>
                {#if canDelete}
                    <Button
                        level={-3}
                        ariaLabel={`${msgRemove}: ${user.email}`}
                        onclick={() => onRemove(user.id)}
                    >
                        <IconTrash width="1rem" />
                    </Button>
                {/if}
            </li>
        {/each}
    </ul>

    {#if users.length > 0}
        <div class="flex items-center gap-1 border-t pt-2 text-sm">
            <UiButton size="icon-sm" variant="ghost" aria-label="Previous page" disabled={page <= 1} onclick={() => (page = Math.min(page, pages) - 1)}>
                <ChevronLeft class="size-4" />
            </UiButton>
            <span class="whitespace-nowrap tabular-nums">{Math.min(page, pages)} / {pages}</span>
            <UiButton size="icon-sm" variant="ghost" aria-label="Next page" disabled={page >= pages} onclick={() => (page = Math.min(page, pages) + 1)}>
                <ChevronRight class="size-4" />
            </UiButton>
            <Select.Root type="single" value={String(pageSize)} onValueChange={v => { pageSize = Number(v); page = 1; }}>
                <Select.Trigger size="sm" class="ml-auto w-fit" aria-label="Entries per page" title="Entries per page">
                    {pageSize}
                </Select.Trigger>
                <Select.Content>
                    {#each PAGE_SIZES as size (size)}
                        <Select.Item value={String(size)} label={String(size)}>{size}</Select.Item>
                    {/each}
                </Select.Content>
            </Select.Root>
            <span class="text-muted-foreground whitespace-nowrap">Total: {usersFiltered.length}</span>
        </div>
    {/if}
</div>
