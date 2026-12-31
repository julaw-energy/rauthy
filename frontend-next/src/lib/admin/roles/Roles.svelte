<script lang="ts">
    import { tx } from '$lib/text';
    import ErrorAlert from '$lib5/ErrorAlert.svelte';
    import { onMount } from 'svelte';
    import { toast } from 'svelte-sonner';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { fetchDelete, fetchGet, fetchPut } from '$api/fetch';
    import { useTrigger } from '$lib/state/callback.svelte';
    import type { RoleResponse } from '$api/types/roles.ts';
    import DataTable from '$lib/components/data-table/data-table.svelte';
    import { fnTextCol, textCol } from '$lib/components/data-table/columns';
    import type { FeaturedColumnDef } from '$lib/components/data-table/data-table-features';
    import type { EditConfig } from '$lib/components/data-table/data-table.svelte';
    import type { RowDeletion } from '$lib/components/data-table/row-deletion';
    import { PATTERN_ROLE_SCOPE } from '$utils/patterns';
    import ButtonAddModal from '$lib5/button/ButtonAddModal.svelte';
    import ContentAdmin from '$lib5/ContentAdmin.svelte';
    import ListDetails from '$lib5/ListDetails.svelte';
    import RoleDetails from '$lib5/admin/roles/RoleDetails.svelte';
    import { useParam } from '$state/param.svelte';
    import { BadgeCheck } from '@lucide/svelte';
    import SendMail from '$lib5/SendMail.svelte';
    import { Mail, Users } from '@lucide/svelte';
    import Modal from '$lib5/Modal.svelte';
    import RoleUsers from '$lib5/admin/roles/RoleUsers.svelte';
    import Button from '$lib/components/ui/button/button.svelte';
    import RoleAddNew from '$lib5/admin/roles/RoleAddNew.svelte';

    let ta = useI18nAdmin();

    let refAddNew: undefined | HTMLButtonElement = $state();
    let tr = useTrigger();
    tr.set('navMain', () => refAddNew?.focus());

    // bumping this re-creates the add form, so "save & add another" starts with an empty one
    let addNonce = $state(0);

    // "Email" row / selection action: one shared dialog, pre-filled with the chosen roles
    let mailOpen = $state(false);
    let mailInitial: { roles: string[] } = $state({ roles: [] });
    function emailTo(names: string[]) {
        mailInitial = { roles: names };
        mailOpen = true;
    }
    let closeModal: undefined | (() => void) = $state();

    // v0.38.0: the users of a role, as a row action (upstream shows them in a details tab)
    let usersOf: undefined | RoleResponse = $state();
    let usersOpen = $state(false);
    function showUsers(x: RoleResponse) {
        usersOf = x;
        usersOpen = true;
    }

    let err = $state('');
    let roles: RoleResponse[] = $state([]);

    const metaText = (x: RoleResponse) => (x.meta === undefined || x.meta === null ? '' : JSON.stringify(x.meta));

    const columns: FeaturedColumnDef<RoleResponse>[] = [
        textCol<RoleResponse>('id', 'ID', { size: 260 }),
        textCol<RoleResponse>('name', ta.common.name, { size: 260 }),
        fnTextCol<RoleResponse>('meta', 'Metadata (JSON)', x => metaText(x), { size: 420 }),
    ];

    const editable: EditConfig<RoleResponse> = {
        columns: {
            meta: {
                read: metaText,
                placeholder: '{"key": "value"}',
                validate: v => {
                    try {
                        JSON.parse(v);
                        return null;
                    } catch {
                        return 'Not valid JSON';
                    }
                },
            },
            name: { required: true, maxLength: 32, pattern: PATTERN_ROLE_SCOPE } },
        canEdit: x => !(x.name === 'rauthy_admin'),
        save: async (x, changes) => {
            if (changes.name !== undefined && roles.some(o => o.id !== x.id && o.name === changes.name)) {
                throw new Error(ta.common.nameExistsAlready);
            }
            let res = await fetchPut(`/auth/v1/roles/${x.id}`, { role: changes.name ?? x.name, meta: metaFrom(changes.meta, x.meta) });
            if (res.error) throw new Error(res.error.message);
        },
        onSaved: fetchRoles,
    };

    const metaFrom = (text: string | undefined, current: RoleResponse['meta']) =>
        text === undefined ? current : text.trim() === '' ? undefined : JSON.parse(text);

    const remove: RowDeletion<RoleResponse> = {
        label: x => x.name,
        canRemove: x => !(x.name === 'rauthy_admin'),
        run: async x => {
            let res = await fetchDelete(`/auth/v1/roles/${x.id}`);
            if (res.error) throw new Error(res.error.message);
        },
        onDeleted: fetchRoles,
    };

    let rid = useParam('rid');
    let role = $derived(roles.find(x => x.id === rid.get()));

    onMount(() => {
        fetchRoles();
    });

    async function fetchRoles() {
        let res = await fetchGet<RoleResponse[]>('/auth/v1/roles');
        if (res.body) {
            roles = res.body;
        } else {
            err = res.error?.message || 'Error';
        }
    }

    function onSave() {
        fetchRoles();
    }

    async function onAddNew(id: string, another?: boolean) {
        if (another) {
            addNonce++;
            toast.success(tx('saved'));
            await fetchRoles();
            return;
        }
        closeModal?.();
        await fetchRoles();
        rid.set(id);
    }
</script>

{#snippet addEntry()}
    <ButtonAddModal bind:ref={refAddNew} level={roles.length === 0 ? 1 : 2} bind:closeModal alignRight>
                        {#key addNonce}
                            <RoleAddNew onSave={onAddNew} {roles} />
                        {/key}
                    </ButtonAddModal>
{/snippet}

<ContentAdmin>
    <SendMail bind:open={mailOpen} initial={mailInitial} trigger={false} />
    <Modal bind:showModal={usersOpen} ariaLabel={ta.nav.users}>
        {#if usersOf}
            <h3 class="text-lg font-semibold">{ta.nav.users}: {usersOf.name}</h3>
            <RoleUsers role={usersOf} />
        {/if}
    </Modal>
    {#if err}
        <ErrorAlert {err} />
    {/if}

    <div id="roles" class="min-h-0">
        <ListDetails
            id="roles"
            items={roles.map(r => ({ id: r.id, title: r.name, icon: BadgeCheck, sort: { [ta.common.name]: r.name.toLowerCase(), ID: r.id } }))}
            selected={role?.id}
            onSelect={id => rid.set(id)}
            title={role?.name ?? ''}
            header={false}
            actions={addEntry}
        >
            {#snippet table(viewSwitch)}
        <DataTable
            leading={viewSwitch}
            onRowClick={x => rid.set(x.id)}
            data={roles}
            {columns}
            clientSide
            searchable
            getRowId={x => x.id}
            {editable}
            {remove}
            rowActionsWidth={80}
            onFetch={fetchRoles}
        >
            {#snippet rowActions(x)}
                <Button variant="ghost" size="icon-sm" aria-label={ta.nav.users} title={ta.nav.users} onclick={() => showUsers(x)}>
                    <Users class="size-4" />
                </Button>
                <Button variant="ghost" size="icon-sm" aria-label={tx('sendEmail')} title={tx('sendEmail')} onclick={() => emailTo([x.name])}>
                    <Mail class="size-4" />
                </Button>
            {/snippet}
            {#snippet selectionActions(rows)}
                <Button size="sm" variant="outline" onclick={() => emailTo(rows.map(r => r.name))}>
                    <Mail class="size-4" />Email selected
                </Button>
            {/snippet}
            {#snippet toolbar()}
                <div class="ml-auto">
                    {@render addEntry()}
                </div>
            {/snippet}
        </DataTable>
            {/snippet}
            {#snippet detail()}
                {#if role}
                    {#key role.id}
                        <RoleDetails {role} {roles} {onSave} />
                    {/key}
                {/if}
            {/snippet}
        </ListDetails>
    </div>
</ContentAdmin>
