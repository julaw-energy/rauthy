<script lang="ts">
    import { tick } from 'svelte';
    import { Search, X } from '@lucide/svelte';
    import { Input } from '$lib/components/ui/input';
    import { Button } from '$lib/components/ui/button';
    import * as InputGroup from '$lib/components/ui/input-group';
    import * as Select from '$lib/components/ui/select';
    import { phone } from '$lib/isPhone.svelte';

    // A search box that is only an icon on a phone, until it is tapped. It stays open while it has a text.
    let {
        value = $bindable(''),
        placeholder = 'Search',
        expanded = $bindable(true),
        class: className = '',
        options,
        option = $bindable(''),
    }: {
        value?: string;
        placeholder?: string;
        /** whether the input is shown, for a toolbar that needs to make room for it */
        expanded?: boolean;
        class?: string;
        /** what can be searched by: shows a dropdown in front of the text, as one input group */
        options?: string[];
        option?: string;
    } = $props();

    let opened = $state(false);
    let input: HTMLInputElement | null = $state(null);

    $effect(() => {
        expanded = !phone.value || opened || !!value;
    });

    async function show() {
        opened = true;
        await tick();
        input?.focus();
    }

    function hide() {
        value = '';
        opened = false;
    }
</script>

{#snippet closeButton(position: string)}
    <button type="button" class="text-muted-foreground {position}" aria-label="Close search" onclick={hide}>
        <X class="size-4" />
    </button>
{/snippet}

{#if expanded && options}
    <InputGroup.Root class="border-input dark:bg-input/50 h-8 min-w-0 bg-white dark:border-transparent {className}">
        <InputGroup.Addon class="h-full py-0 pl-0 has-[>button]:ml-0">
            <Select.Root type="single" bind:value={option}>
                <Select.Trigger
                    aria-label="Search by"
                    class="border-r-border h-full! rounded-r-none border-0 border-r bg-transparent shadow-none dark:bg-transparent"
                >
                    {option}
                </Select.Trigger>
                <Select.Content>
                    {#each options as o (o)}
                        <Select.Item value={o} label={o}>{o}</Select.Item>
                    {/each}
                </Select.Content>
            </Select.Root>
        </InputGroup.Addon>
        <InputGroup.Input {placeholder} aria-label={placeholder} bind:ref={input} bind:value />
        {#if phone.value}
            <InputGroup.Addon align="inline-end">{@render closeButton('')}</InputGroup.Addon>
        {/if}
    </InputGroup.Root>
{:else if expanded}
    <div class="relative min-w-0 {className}">
        <Search class="text-muted-foreground absolute top-1/2 left-2.5 size-4 -translate-y-1/2" />
        <Input class="h-8 pl-8 {phone.value ? 'pr-8' : ''}" {placeholder} aria-label={placeholder} bind:ref={input} bind:value />
        {#if phone.value}
            {@render closeButton('absolute top-1/2 right-2 -translate-y-1/2')}
        {/if}
    </div>
{:else}
    <Button variant="outline" size="icon-sm" aria-label={placeholder} title={placeholder} onclick={show}>
        <Search class="size-4" />
    </Button>
{/if}
