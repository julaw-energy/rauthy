<script lang="ts">
    import * as Select from '$lib/components/ui/select/index.js';
    import { Label } from '$lib/components/ui/label';
    import * as Popover from '$lib/components/ui/popover';
    import * as Command from '$lib/components/ui/command';
    import { cn } from '$lib/utils';
    import { Check, ChevronDown } from '@lucide/svelte';
    import { genKey } from '$utils/helpers';

    // A plain single choice from a fixed list. Empty = no value (offered unless `required`).
    let {
        id = genKey(),
        name,
        value = $bindable(),
        label = '',
        items,
        required = false,
        disabled = false,
        searchable = false,
        onChange,
    }: {
        id?: string;
        name?: string;
        value?: string | null;
        label?: string;
        items: { value: string; label: string }[];
        required?: boolean;
        disabled?: boolean;
        /** type to filter the list (for long lists); item labels must be unique */
        searchable?: boolean;
        onChange?: (value: string) => void;
    } = $props();

    let current = $derived(items.find(i => i.value === value));
    let open = $state(false);

    function pick(v: string) {
        value = v;
        onChange?.(v);
        open = false;
    }
</script>

<div class="grid w-full gap-1.5">
    {#if label}
        <Label for={id}>{label}{#if required}<span class="text-destructive">*</span>{/if}</Label>
    {/if}
    <input type="hidden" {name} value={value ?? ''} />
    {#if searchable}
        <Popover.Root bind:open>
            <Popover.Trigger
                {id}
                {disabled}
                aria-label={label}
                class="border-input bg-white dark:bg-input/50 dark:border-transparent focus-visible:ring-ring/30 flex h-9 w-full items-center justify-between gap-1.5 rounded-3xl border px-3 py-2 text-sm whitespace-nowrap outline-none focus-visible:ring-3"
            >
                <span class={cn('truncate', !current && 'text-muted-foreground')}>
                    {current?.label ?? '—'}
                </span>
                <ChevronDown class="text-muted-foreground size-4 shrink-0" />
            </Popover.Trigger>
            <Popover.Content class="w-(--bits-popover-anchor-width) min-w-56 p-0" align="start">
                <Command.Root>
                    <Command.Input placeholder="Search…" />
                    <Command.List style="max-height:16rem">
                        <Command.Empty>-</Command.Empty>
                        <Command.Group>
                            {#if !required}
                                <Command.Item value="—" onSelect={() => pick('')}>
                                    <Check class={cn('size-4', value && 'opacity-0')} />
                                    —
                                </Command.Item>
                            {/if}
                            {#each items as i (i.value)}
                                <Command.Item value={i.label} onSelect={() => pick(i.value)}>
                                    <Check class={cn('size-4', i.value !== value && 'opacity-0')} />
                                    <span class="truncate">{i.label}</span>
                                </Command.Item>
                            {/each}
                        </Command.Group>
                    </Command.List>
                </Command.Root>
            </Popover.Content>
        </Popover.Root>
    {:else}
    <Select.Root
        type="single"
        value={value ?? ''}
        onValueChange={v => {
            value = v;
            onChange?.(v);
        }}
        {disabled}
    >
        <Select.Trigger {id} class="w-full" aria-label={label}>
            <span class={current ? '' : 'text-muted-foreground'}>{current?.label ?? '—'}</span>
        </Select.Trigger>
        <Select.Content>
            {#if !required}
                <Select.Item value="" label="—">—</Select.Item>
            {/if}
            {#each items as i (i.value)}
                <Select.Item value={i.value} label={i.label}>{i.label}</Select.Item>
            {/each}
        </Select.Content>
    </Select.Root>
    {/if}
</div>
