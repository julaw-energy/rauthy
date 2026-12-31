<script lang="ts">
    import { tx } from '$lib/text';
    import ListDetails from '$lib/ListDetails.svelte';
    import UserPicture from '$lib/UserPicture.svelte';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import { onMount, untrack } from 'svelte';
    import { toast } from 'svelte-sonner';
    import type { PaginationState } from '@tanstack/svelte-table';
    import { fetchDelete, fetchGet } from '$api/fetch';
    import { useSession } from '$state/session.svelte';
    import type { RowDeletion } from '$lib/components/data-table/row-deletion';
    import type { UserResponse, UserResponseSimple } from '$api/types/user.ts';
    import type { GroupResponse } from '$api/types/groups.ts';
    import type { RoleResponse } from '$api/types/roles.ts';
    import type { AuthProviderTemplate } from '$api/templates/AuthProvider';
    import type { UserValuesConfig } from '$api/templates/UserValuesConfig';
    import { useParam } from '$state/param.svelte';
    import { useTrigger } from '$lib/state/callback.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchSearchServer, type SearchParamsIdxUser } from '$utils/search';
    import { ArrowDownNarrowWide, ArrowUpNarrowWide, Mail, Search, UserX } from '@lucide/svelte';
    import * as Select from '$lib/components/ui/select';
    import Button from '$lib/components/ui/button/button.svelte';
    import IconEnvelope from '$icons/IconEnvelope.svelte';
    import DataTable from '$lib/components/data-table/data-table.svelte';
    import { isSystemUserId } from '$lib5/admin/audit/system';
    import CollapsibleSearch from '$lib/CollapsibleSearch.svelte';
    import DeletedUsers from '$lib5/admin/audit/DeletedUsers.svelte';
    import { componentCol, dateCol, textCol } from '$lib/components/data-table/columns';
    import type { FeaturedColumnDef } from '$lib/components/data-table/data-table-features';
    import ButtonAddModal from '$lib5/button/ButtonAddModal.svelte';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import DetailsSheet from '$lib5/DetailsSheet.svelte';
    import SendMail from '$lib5/SendMail.svelte';
    import EmailJobs from '$lib5/EmailJobs.svelte';
    import UserAddNew from '$lib5/admin/users/UserAddNew.svelte';
    import UserDetails from '$lib5/admin/users/UserDetails.svelte';
    import UserCell from '$lib5/admin/users/UserCell.svelte';

    let t = useI18n();
    let ta = useI18nAdmin();

    let refAddNew: undefined | HTMLButtonElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => refAddNew?.focus());

    // bumping this re-creates the add form, so "save & add another" starts with an empty one
    let addNonce = $state(0);

    // "Email" row / selection action: one shared dialog, pre-filled with the chosen users
    let mailOpen = $state(false);
    let mailInitial: { users: { id: string; label: string }[] } = $state({ users: [] });
    function emailTo(list: { id: string; email: string }[]) {
        mailInitial = { users: list.map(u => ({ id: u.id, label: u.email })) };
        mailOpen = true;
    }
    let closeModal: undefined | (() => void) = $state();
    let err = $state('');

    let userValuesConfig: undefined | UserValuesConfig = $state();
    let users: UserResponseSimple[] = $state([]);
    let uid = useParam('uid');
    let userId: undefined | string = $derived(uid.get());

    let providers: AuthProviderTemplate[] = $state([]);
    let groups: GroupResponse[] = $state([]);
    let roles: RoleResponse[] = $state([]);

    // server side pagination (SSP) kicks in for large installations (HTTP 206)
    let useServerSide = $state(false);
    let sspHeaders: undefined | Headers = $state();
    let sspPageSize = $state(20);
    let sspPage = $state(1);
    let sspToken: string | undefined | null = $state();
    let sspTotal = $state(0);
    let isSearchedServer = $state(false);
    let fetching = $state(false);

    // v0.38.0: name and username search. 'Name' is filtered in memory while the whole list is loaded,
    // 'Username' is not part of the list and always asks the server.
    const SEARCH_NAME = ta.users.searchName ?? 'Name';
    const SEARCH_USERNAME = ta.users.searchUsername ?? 'Username';
    const searchOptions = ['E-Mail', 'ID', SEARCH_NAME, SEARCH_USERNAME];
    let searchOption = $state(searchOptions[0]);
    let searchValue = $state('');
    // the server's answer for a username search while the whole list is loaded
    let usernameResults: undefined | UserResponseSimple[] = $state();
    // limit how often typing can trigger a server search
    const SERVER_SEARCH_THROTTLE_MS = 250;
    let serverSearchId = 0;

    const columns: FeaturedColumnDef<UserResponseSimple>[] = [
        textCol<UserResponseSimple>('id', 'ID', { size: 230 }),
        componentCol<UserResponseSimple, Record<string, never>>('user', 'User', UserCell, undefined, {
            accessorFn: (u: UserResponseSimple) => `${u.email} ${u.given_name ?? ''} ${u.family_name ?? ''}`,
            enableColumnFilter: true,
            size: 320,
            meta: { dataType: 'text', filter: { type: 'text' } },
        }),
        dateCol<UserResponseSimple>('created_at', 'Created'),
        dateCol<UserResponseSimple>('last_login', 'Last Login'),
    ];

    let usersShown = $derived.by(() => {
        if (useServerSide) return users;
        const q = searchValue.toLowerCase();
        if (!q) return users;
        if (searchOption === SEARCH_USERNAME) return usernameResults ?? [];
        if (searchOption === SEARCH_NAME) {
            return users.filter(
                (u) =>
                    u.given_name?.toLowerCase().includes(q) ||
                    u.family_name?.toLowerCase().includes(q),
            );
        }
        return searchOption === searchOptions[0]
            ? users.filter((u) => u.email?.toLowerCase().includes(q))
            : users.filter((u) => u.id.toLowerCase().includes(q));
    });

    // the order of the list view (the table view sorts by its column headers)
    const sortOptions = [t.common.email, 'ID', t.account.userCreated, ta.users.lastLogin];
    let sortBy = $state(sortOptions[0]);
    let sortUp = $state(true);
    let usersSorted = $derived.by(() => {
        const dir = sortUp ? 1 : -1;
        return usersShown.toSorted((a, b) => {
            if (sortBy === sortOptions[1]) return dir * a.id.localeCompare(b.id);
            if (sortBy === sortOptions[2]) return dir * (a.created_at - b.created_at);
            // never logged in counts as the oldest
            if (sortBy === sortOptions[3]) return dir * ((a.last_login ?? 0) - (b.last_login ?? 0));
            return dir * a.email.localeCompare(b.email);
        });
    });

    let session = useSession('admin');
    // the list of deleted users, with what is kept of them and a way to wipe it
    let searchOpen = $state(true);
    let showDeleted = $state(false);
    // deleting users stays full-admin only (like in the details); nobody deletes their own account here
    const remove: RowDeletion<UserResponseSimple> = {
        label: x => x.email,
        canRemove: x => session.isAdmin() && x.id !== session.get()?.user_id && !isSystemUserId(x.id),
        run: async x => {
            let res = await fetchDelete(`/auth/v1/users/${x.id}`);
            if (res.error) throw new Error(res.error.message);
        },
        onDeleted: () => fetchUsers(sspHeaders ? `page_size=${sspPageSize}` : undefined),
    };

    onMount(() => {
        fetchUsers('page_size=' + sspPageSize);
        fetchUserValuesConfig();
        fetchAuthProviders();
        fetchRoles();
        fetchGroups();
    });

    $effect(() => {
        const q = searchValue.toLowerCase();
        const option = searchOption;
        const paginated = useServerSide;
        if (!paginated && option !== SEARCH_USERNAME) {
            return;
        }
        if (paginated && q.length < 3) {
            if (isSearchedServer) {
                untrack(() => fetchUsers('page_size=' + sspPageSize));
                isSearchedServer = false;
            }
            return;
        }
        if (!q) {
            usernameResults = undefined;
            return;
        }
        const id = ++serverSearchId;
        const timer = setTimeout(() => searchServer(q, option, paginated, id), SERVER_SEARCH_THROTTLE_MS);
        return () => clearTimeout(timer);
    });

    async function searchServer(q: string, option: string, paginated: boolean, id: number) {
        isSearchedServer = paginated;
        const idx: SearchParamsIdxUser =
            option === searchOptions[0]
                ? 'email'
                : option === 'ID'
                  ? 'id'
                  : option === SEARCH_NAME
                    ? 'name'
                    : 'username';
        let res = await fetchSearchServer<UserResponseSimple[]>({ ty: 'user', idx, q });
        if (id !== serverSearchId) return;
        if (res.body) {
            if (paginated) users = res.body;
            else usernameResults = res.body;
        } else {
            console.error(res.error);
        }
    }

    async function fetchUserValuesConfig() {
        let res = await fetchGet<UserValuesConfig>('/auth/v1/users/values_config');
        if (res.body) {
            userValuesConfig = res.body;
        } else {
            console.error(res);
        }
    }

    async function fetchUsers(urlParams?: string): Promise<[number, Headers]> {
        fetching = true;
        let url = `/auth/v1/users`;
        if (urlParams) {
            url += `?${urlParams}`;
        }

        let res = await fetchGet<UserResponse[]>(url);
        if (res.error) {
            err = 'Error fetching users: ' + res.error.message;
        } else if (res.body) {
            err = '';
            if (res.status === 206) {
                useServerSide = true;
                parseSspHeaders(res.headers);
            } else {
                useServerSide = false;
                sspHeaders = undefined;
            }
            users = res.body;
        }
        fetching = false;

        return [res.status, res.headers];
    }

    function parseSspHeaders(headers: Headers) {
        sspHeaders = headers;
        sspPageSize = Number.parseInt(headers.get('x-page-size') || '20');
        sspToken = headers.get('x-continuation-token');
        sspTotal = Number.parseInt(headers.get('x-user-count') || '0');
    }

    // The server only knows "next" and "previous" pages (continuation tokens), so jumps walk there.
    async function handleFetch(pg: PaginationState) {
        if (pg.pageSize !== sspPageSize) {
            sspPageSize = pg.pageSize;
            sspToken = undefined;
            await fetchUsers(`page_size=${pg.pageSize}`);
            sspPage = 1;
            return;
        }
        const target = pg.pageIndex + 1;
        if (target === 1) {
            sspToken = undefined;
            await fetchUsers(`page_size=${sspPageSize}`);
            sspPage = 1;
            return;
        }
        while (sspPage !== target) {
            const backwards = target < sspPage;
            let params = `page_size=${sspPageSize}`;
            if (backwards) {
                if (sspPage === 2) {
                    sspToken = undefined;
                    await fetchUsers(params);
                    sspPage = 1;
                    continue;
                }
                params += `&backwards=true&offset=${users.length - 1}`;
            }
            if (sspToken) {
                params += `&continuation_token=${sspToken}`;
            }
            await fetchUsers(params);
            sspPage += backwards ? -1 : 1;
        }
    }

    async function fetchAuthProviders() {
        let res = await fetchGet<AuthProviderTemplate[]>('/auth/v1/providers/minimal');
        if (res.body) {
            providers = res.body;
        } else {
            err = res.error?.message || 'Error';
        }
    }

    async function fetchRoles() {
        let res = await fetchGet<RoleResponse[]>('/auth/v1/roles');
        if (res.body) {
            roles = res.body.toSorted((a, b) => a.name.localeCompare(b.name));
        } else {
            err = res.error?.message || 'Error';
        }
    }

    async function fetchGroups() {
        let res = await fetchGet<GroupResponse[]>('/auth/v1/groups');
        if (res.body) {
            groups = res.body.toSorted((a, b) => a.name.localeCompare(b.name));
        } else {
            err = res.error?.message || 'Error';
        }
    }

    async function onAddNew(id: string, another?: boolean) {
        if (another) {
            addNonce++;
            toast.success(tx('saved'));
            await fetchUsers();
            return;
        }
        closeModal?.();
        await fetchUsers();
        uid.set(id);
    }

    // the deleted user's panel must not stay open
    function onDeleted() {
        uid.set(undefined);
    }

    function onSave() {
        fetchUsers();
        fetchRoles();
        fetchGroups();
        searchValue = '';
    }
</script>

    {#snippet mailTools(labels?: boolean)}
        <Button variant="ghost" size="icon-sm" aria-label={ta.email.sendMail} title={ta.email.sendMail} onclick={() => emailTo([])}>
            <IconEnvelope width="1.3rem" />
        </Button>
        <EmailJobs />
        {#if session.isAdmin()}
            <Button variant="outline" size={labels ? 'sm' : 'icon-sm'} aria-label={tx('deletedUsers')} title={tx('deletedUsers')} onclick={() => (showDeleted = true)}>
                <UserX class="size-4" />{#if labels}<span class="hidden xl:inline">{tx('deletedUsers')}</span>{/if}
            </Button>
        {/if}
    {/snippet}

    {#snippet addUser()}
                    <ButtonAddModal bind:ref={refAddNew} level={roles.length === 0 ? 1 : 2} bind:closeModal alignRight class="h-8 px-3">
                        {#key addNonce}
                            <UserAddNew config={userValuesConfig} onSave={onAddNew} {roles} {groups} />
                        {/key}
                    </ButtonAddModal>
    {/snippet}

<ContentAdmin>
    {#if mailOpen}
        <SendMail bind:open={mailOpen} initial={mailInitial} {groups} {roles} trigger={false} />
    {/if}
    {#if err}
        <ErrorAlert {err} />
    {/if}

    <div id="users" class="min-h-0">
        <ListDetails
            id="users"
            header={false}
            items={usersSorted.map(u => ({
                id: u.id,
                // like upstream: the name is the title, the e-mail sits under it (the e-mail alone if there is no name)
                title: [u.given_name, u.family_name].filter(Boolean).join(' ') || u.email,
                subtitle: [u.given_name, u.family_name].some(Boolean) ? u.email : '',
            }))}
            selected={userValuesConfig ? userId : undefined}
            onSelect={id => uid.set(id)}
            title={users.find(u => u.id === userId)?.email ?? ta.nav.users}
            actions={addUser}
            server={sspHeaders
                ? {
                      page: sspPage,
                      pageSize: sspPageSize,
                      total: sspTotal,
                      fetching,
                      go: (page, pageSize) => handleFetch({ pageIndex: page - 1, pageSize }),
                  }
                : undefined}
        >
            {#snippet search()}
                <CollapsibleSearch placeholder={t.common.search} bind:value={searchValue} options={searchOptions} bind:option={searchOption} />
                <div class="mt-2 flex items-center gap-1">
                    <Select.Root type="single" bind:value={sortBy}>
                        <Select.Trigger size="sm" class="min-w-0" aria-label={tx('sortBy')} title={tx('sortBy')}>
                            <span class="truncate">{sortBy}</span>
                        </Select.Trigger>
                        <Select.Content>
                            {#each sortOptions as o (o)}
                                <Select.Item value={o} label={o}>{o}</Select.Item>
                            {/each}
                        </Select.Content>
                    </Select.Root>
                    <Button variant="ghost" size="icon-sm" class="mr-auto" aria-label={sortUp ? tx('ascending') : tx('descending')} title={sortUp ? tx('ascending') : tx('descending')} onclick={() => (sortUp = !sortUp)}>
                        {#if sortUp}<ArrowUpNarrowWide class="size-4" />{:else}<ArrowDownNarrowWide class="size-4" />{/if}
                    </Button>
                    {@render mailTools()}
                </div>
            {/snippet}
            {#snippet leading(item)}
                {@const u = usersShown.find(u => u.id === item.id)}
                {#if u}
                    <UserPicture
                        fallbackCharacters={(u.given_name?.[0] || u.email[0]) + (u.family_name?.[0] || '')}
                        userId={u.id}
                        pictureId={u.picture_id}
                        size="small"
                        disableUpload
                    />
                {/if}
            {/snippet}
            {#snippet table(viewSwitch)}
        <DataTable
            leading={viewSwitch}
            data={usersShown}
            {columns}
            clientSide={!sspHeaders}
            paginationData={sspHeaders
                ? { page: sspPage, limit: sspPageSize, totalRows: sspTotal }
                : undefined}
            {handleFetch}
            {fetching}
            onFetch={() => fetchUsers(sspHeaders ? `page_size=${sspPageSize}` : undefined)}
            getRowId={(u) => u.id}
            remove={session.isAdmin() ? remove : undefined}
            onRowClick={(u) => {
                uid.set(u.id);
                tr.trigger('navSubSub');
            }}
            initialSorting={[{ id: 'created_at', desc: true }]}
        >
            {#snippet rowActions(u)}
                <!-- a system user has no mailbox -->
                {#if !isSystemUserId(u.id)}
                    <Button variant="ghost" size="icon-sm" aria-label={tx('sendEmail')} title={tx('sendEmail')} onclick={() => emailTo([u])}>
                        <Mail class="size-4" />
                    </Button>
                {/if}
            {/snippet}
            {#snippet selectionActions(rows)}
                <Button size="sm" variant="outline" onclick={() => emailTo(rows)}>
                    <Mail class="size-4" />Email selected
                </Button>
            {/snippet}
            {#snippet toolbar()}
                <div class={searchOpen ? 'min-w-40 max-w-72 flex-1 max-sm:max-w-none max-sm:basis-full' : ''}>
                    <CollapsibleSearch class="w-full" placeholder={t.common.search} bind:value={searchValue} bind:expanded={searchOpen} options={searchOptions} bind:option={searchOption} />
                </div>
                <div class="flex items-center gap-1">
                    {@render mailTools(true)}
                    {@render addUser()}
                </div>
            {/snippet}
        </DataTable>
            {/snippet}
            {#snippet detail()}
                {#if userId && userValuesConfig}
                    {#key userId}
                        <UserDetails {userValuesConfig} {userId} {providers} {roles} {groups} {onSave} {onDeleted} onEmail={u => emailTo([u])} />
                    {/key}
                {/if}
            {/snippet}
        </ListDetails>
    </div>
</ContentAdmin>

<DetailsSheet open={showDeleted} title={tx('deletedUsers')} onClose={() => (showDeleted = false)} wide>
    {#if showDeleted}
        <DeletedUsers />
    {/if}
</DetailsSheet>
