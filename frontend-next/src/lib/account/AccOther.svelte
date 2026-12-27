<script lang="ts">
    import { editGuard } from '$lib/unsaved.svelte';
    import { Tags } from '@lucide/svelte';
    import EmptyState from '$lib/EmptyState.svelte';
    import Msg from '$lib5/Msg.svelte';
    import Button from '$lib5/button/Button.svelte';
    import { fade } from 'svelte/transition';
    import { useI18n } from '$state/i18n.svelte.js';
    import type {
        UserAttrValueRequest,
        UserAttrValuesUpdateRequest,
        UserResponse,
    } from '$api/types/user.ts';
    import IconCheck from '$icons/IconCheck.svelte';
    import { fetchGet, fetchPut } from '$api/fetch';
    import type {
        UserEditableAttrResponse,
        UserEditableAttrsResponse,
    } from '$api/types/user_attrs';
    import { onMount } from 'svelte';
    import InputAttr from '$lib5/form/InputAttr.svelte';
    import { attrFromText, attrToText, validateAttr } from '$lib5/attrTypes';

    let {
        user = $bindable(),
        viewModePhone,
    }: {
        user: UserResponse;
        viewModePhone?: boolean;
    } = $props();

    let t = useI18n();

    let err = $state('');
    let success = $state(false);
    // bumped after a save, so verifiable attributes reload their verification state
    let saved = $state(0);

    let attrs: UserEditableAttrResponse[] = $state([]);
    // the empty message must not flash before the answer is there
    let loaded = $state(false);

    onMount(() => {
        fetchAttrs();
    });

    async function fetchAttrs() {
        let res = await fetchGet<UserEditableAttrsResponse>(
            `/auth/v1/users/${user.id}/attr/editable`,
        );
        if (res.body) {
            attrs = res.body.values.map(v => {
                v.value = attrToText(v.typ, v.value);
                return v;
            });
        } else {
            err = res.error?.message || 'Error fetching User Attributes';
        }
        loaded = true;
    }

    const edits = editGuard(() => attrs, { dom: true });

    async function onSubmit() {
        err = '';

        for (let a of attrs) {
            let msg = validateAttr(a, a.value);
            if (msg) {
                err = `${a.name}: ${msg}`;
                return;
            }
        }

        let userKeys = attrs.map(a => a.name);
        let payload: UserAttrValuesUpdateRequest = {
            values: attrs
                .filter(a => (a.value && a.value.trim()) || userKeys.includes(a.name))
                .map(a => {
                    let v: UserAttrValueRequest = {
                        key: a.name,
                        // `null` deletes the value; `undefined` would drop the field and the backend rejects that
                        value: attrFromText(a.typ, a.value) ?? null,
                    };
                    return v;
                }),
        };

        let res = await fetchPut(`/auth/v1/users/${user.id}/attr`, payload);
        if (res.error) {
            err = res.error.message;
        } else {
            edits.reset();
            success = true;
            saved++;
            setTimeout(() => {
                success = false;
            }, 3000);

            await fetchAttrs();
        }
    }
</script>

<div class="mx-auto grid w-full max-w-3xl gap-4" {@attach edits.watch}>
    <!-- like the Edit tab: one column on a phone, two where there is room -->
    <div class="grid items-start gap-4 md:grid-cols-2">
        {#each attrs as a (a.name)}
            <!-- a text area and a JSON field (untyped) need the width: they span both columns -->
            <div class="min-w-0 {a.typ === 'text' || !a.typ ? 'md:col-span-2' : ''}">
                <InputAttr def={a} bind:value={a.value} onEnter={onSubmit} userId={user.id} refresh={saved} />
            </div>
        {/each}
    </div>

    {#if attrs.length > 0}
        <div class="flex items-center gap-3">
            {#if edits.dirty}
                <Button onclick={onSubmit}>
                    {t.common.save}
                </Button>
            {/if}
            <Msg {success} {err} />
        </div>
    {:else if err}
        <Msg {err} />
    {:else if loaded}
        <EmptyState icon={Tags} text={t.account.noEditableAttributes ?? 'No editable attributes.'} />
    {/if}
</div>
