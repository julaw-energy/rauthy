<script lang="ts">
    import { fetchGet } from '$api/fetch.ts';
    import Button from '$lib5/button/Button.svelte';
    import Input from '$lib5/form/Input.svelte';
    import IconTrash from '$icons/IconTrash.svelte';
    import JsonPathDesc from '$lib5/admin/providers/JsonPathDesc.svelte';
    import { useI18nAdmin } from '$state/i18n_admin.svelte.ts';
    import { PATTERN_CLAIM_VALUE, PATTERN_JSON_PATH } from '$utils/patterns.ts';
    import type { ClaimMapping, ClaimMappingTyp } from '$api/types/auth_provider.ts';
    import type { GroupResponse } from '$api/types/groups.ts';
    import type { RoleResponse } from '$api/types/roles.ts';

    // Mirrors the backend `CLAIM_MAPPINGS_MAX_RULES`.
    const MAX_RULES = 32;
    // Mirrors the backend `RAUTHY_ADMIN_GROUP_PREFIX`.
    const GROUP_ADMIN_PREFIX = 'rauthy_admin:';

    let {
        claimMappings = $bindable(),
        inputWidth,
    }: {
        claimMappings: undefined | ClaimMapping[];
        inputWidth: string;
    } = $props();

    let ta = useI18nAdmin();

    let rules = $derived(claimMappings ?? []);
    let atMax = $derived(rules.length >= MAX_RULES);

    let roleNames = $state<string[]>([]);
    let groupNames = $state<string[]>([]);

    $effect(() => {
        void (async () => {
            let [roles, groups] = await Promise.all([
                fetchGet<RoleResponse[]>('/auth/v1/roles'),
                fetchGet<GroupResponse[]>('/auth/v1/groups'),
            ]);
            roleNames = (roles.body ?? []).map(r => r.name).sort();
            groupNames = (groups.body ?? []).map(g => g.name).sort();
        })();
    });

    // A `rauthy_admin:<group>` role is the delegated admin of that group. It is a role name that
    // never lives in the roles table, so its options come from the groups.
    let roleTargets = $derived([
        ...new Set([...roleNames, ...groupNames.map(g => `${GROUP_ADMIN_PREFIX}${g}`)]),
    ]);

    function targets(typ: ClaimMappingTyp): string[] {
        return typ === 'role' ? roleTargets : groupNames;
    }

    function targetLabel(name: string): string {
        return name.startsWith(GROUP_ADMIN_PREFIX)
            ? `${name} ${ta.providers.config.groupAdminTarget}`
            : name;
    }

    // A saved target that is not a role / group anymore selects nothing: no mapping can happen
    // for it, and the admin picks a real one or removes the rule.
    function selectedTarget(rule: ClaimMapping): string {
        return targets(rule.typ).includes(rule.target) ? rule.target : '';
    }

    function addRule() {
        if (atMax) {
            return;
        }
        if (!claimMappings) {
            claimMappings = [];
        }
        claimMappings.push({
            claim_path: '',
            claim_value: '',
            typ: 'role',
            target: '',
        });
    }

    function removeRule(idx: number) {
        claimMappings?.splice(idx, 1);
    }
</script>

<!-- ported from ../frontend/src/lib/admin/providers/blocks/ProviderClaimMappings.svelte (v0.38.0):
     script verbatim, shadcn markup -->

{#snippet select(
    value: string,
    onchange: (v: string) => void,
    label: string,
    options: { value: string; label: string }[],
    required = false,
)}
    <label class="grid gap-1.5 text-sm">
        <span class="font-medium">{label}</span>
        <select
            class="border-input bg-background focus-visible:ring-ring/50 h-9 w-full rounded-md border px-3 text-sm shadow-xs outline-none focus-visible:ring-[3px] dark:border-foreground/20 dark:bg-foreground/[0.07]"
            {value}
            onchange={ev => onchange(ev.currentTarget.value)}
            aria-label={label}
            {required}
        >
            {#each options as o (o.value)}
                <option value={o.value}>{o.label}</option>
            {/each}
        </select>
    </label>
{/snippet}

<div class="grid gap-3">
    <!-- a built-in translation with <code> tags, never user content -->
    <p class="text-muted-foreground text-sm">{@html ta.providers.config.mapRoleGroups}</p>

    {#each rules as rule, idx (idx)}
        <div class="grid gap-3 rounded-lg border p-3">
            <div class="grid gap-3 sm:grid-cols-2">
                {@render select(
                    rule.typ,
                    v => (rule.typ = v as ClaimMappingTyp),
                    ta.providers.config.mappingTyp,
                    [
                        { value: 'role', label: ta.providers.config.typRole },
                        { value: 'group', label: ta.providers.config.typGroup },
                    ],
                )}
                {@render select(
                    selectedTarget(rule),
                    v => (rule.target = v),
                    ta.providers.config.targetClaim,
                    [
                        { value: '', label: ta.providers.config.noTargetSelected },
                        ...targets(rule.typ).map(name => ({ value: name, label: targetLabel(name) })),
                    ],
                    true,
                )}
                <Input
                    bind:value={rule.claim_path}
                    autocomplete="off"
                    label={ta.providers.config.pathClaim}
                    placeholder="$.groups[*]"
                    pattern={PATTERN_JSON_PATH}
                    width={inputWidth}
                    required
                />
                <Input
                    bind:value={rule.claim_value}
                    autocomplete="off"
                    label={ta.providers.config.valueClaim}
                    placeholder="^tgchat:"
                    pattern={PATTERN_CLAIM_VALUE}
                    width={inputWidth}
                    required
                />
            </div>

            {#if rule.target && selectedTarget(rule) === ''}
                <p class="text-destructive text-sm">
                    {ta.providers.config.targetMissing.replace('{{ target }}', rule.target)}
                </p>
            {/if}
            {#if rule.claim_value.startsWith('~')}
                <p class="text-sm text-amber-600 dark:text-amber-400">{ta.providers.config.regexCost}</p>
            {/if}

            <div class="flex justify-end">
                <Button
                    level={-2}
                    ariaLabel={ta.providers.config.removeMapping}
                    onclick={() => removeRule(idx)}
                >
                    <IconTrash />
                    {ta.providers.config.removeMapping}
                </Button>
            </div>
        </div>
    {/each}

    <div class="flex flex-wrap items-center gap-3">
        <Button level={2} onclick={addRule} isDisabled={atMax}>
            {ta.providers.config.addMapping}
        </Button>
        {#if atMax}
            <span class="text-sm text-amber-600 dark:text-amber-400">{ta.providers.config.maxMappings}</span>
        {/if}
    </div>

    <JsonPathDesc />
</div>
