<script lang="ts">
    import Options from '$lib/Options.svelte';

    // The standard labeled dropdown: the label above, the select below, nothing around it.
    // (`LabeledValue` is a box for read-only values: a select inside it gets a double border.)
    let {
        label,
        required = false,
        ariaLabel,
        options,
        value = $bindable(),
        name,
        withSearch = false,
        maxHeight,
        onChange,
    }: {
        label: string;
        required?: boolean;
        ariaLabel?: string;
        options: string[] | number[];
        value?: string | number;
        name?: string;
        withSearch?: boolean;
        maxHeight?: string;
        onChange?: (value: string | number | undefined) => void;
    } = $props();
</script>

<div class="grid min-w-0 gap-1.5">
    <div class="text-sm font-medium">
        {label}{#if required}<span class="text-destructive">*</span>{/if}
    </div>
    <Options
        ariaLabel={ariaLabel ?? label}
        {options}
        {name}
        {withSearch}
        {maxHeight}
        {onChange}
        bind:value
    />
</div>
