<script lang="ts">
    import { chipClass } from '$lib/chip';
    import { pasteHint, splitValues } from '$lib/splitValues';
    import { X } from '@lucide/svelte';
    import { Badge } from '$lib/components/ui/badge';
    import { Label } from '$lib/components/ui/label';
    import { useI18n } from '$state/i18n.svelte';
    import { genKey } from '$utils/helpers';

    let {
        ref = $bindable(),
        typ = 'text',
        id = genKey(),
        name,
        values = $bindable([]),
        datalist,
        label = '',

        placeholder = '',
        disabled = false,

        maxLength,
        min,
        max,

        required = false,
        pattern,
        isError = $bindable(false),
        errMsg,
        validate,

        width = 'inherit',
        maxHeightList = 'inherit',

        onBlur,
        onEnter,
        onInput,
    }: {
        ref?: undefined | HTMLInputElement;
        typ?: 'text' | 'email' | 'url';
        id?: string;
        name?: string;
        values: string[];
        datalist?: string[];
        label?: string;
        placeholder?: string;
        errMsg?: string;
        // custom validation of the current input, returns an error message if it is invalid
        validate?: (value: string) => string | undefined;
        disabled?: boolean | null | undefined;
        maxLength?: number | null | undefined;
        min?: string;
        max?: string;
        required?: boolean;
        pattern?: string;
        isError?: boolean;
        width?: string;
        maxHeightList?: string;

        onBlur?: () => void;
        onEnter?: () => void;
        onInput?: (value: string) => void;
        onSubmit?: () => void;
    } = $props();

    let t = useI18n();
    const idDatalist = genKey();

    let value = $state('');
    // the box only looks like an input, and its typing part only opens, while it has the focus
    let focused = $state(false);
    let validateErr = $state('');
    // pasted values that failed validation, and how many of that paste were added
    let rejected: { value: string; reason: string }[] = $state([]);
    let added = $state(0);
    let list = $derived(datalist && datalist.length > 0 ? idDatalist : undefined);

    function deleteValue(v: string) {
        values = values.filter((x) => x !== v);
    }

    function onkeydown(ev: KeyboardEvent) {
        if (ev.code === 'Enter') {
            ev.preventDefault();
            handleOnEnter();
            onEnter?.();
        }
    }

    function handleOnEnter() {
        if (value && isValid()) {
            // the chips are keyed by their value, a duplicate would break the list
            if (!values.includes(value)) values = [...values, value];
            value = '';
        }
    }

    // why a value fails the rules a typed one has to pass, checked on an input of its own
    function failure(v: string): string | undefined {
        let msg = validate?.(v);
        if (msg) return msg;
        if (maxLength && v.length > maxLength) return `longer than ${maxLength} characters`;
        let probe = document.createElement('input');
        probe.type = typ;
        if (pattern) probe.pattern = pattern;
        probe.value = v;
        return probe.checkValidity() ? undefined : errMsg || t.common.invalidInput;
    }

    // one value pastes as usual, a list is split and each entry validated on its own
    function onpaste(ev: ClipboardEvent) {
        let parts = splitValues(ev.clipboardData?.getData('text') ?? '', (v) => !failure(v));
        if (parts.length < 2) return;
        ev.preventDefault();

        let fresh: string[] = [];
        rejected = [];
        for (let v of new Set(parts)) {
            let reason = failure(v);
            if (reason) rejected.push({ value: v, reason });
            else if (!values.includes(v)) fresh.push(v);
        }
        added = fresh.length;
        values = [...values, ...fresh];
        if (fresh.length > 0) isError = false;
    }

    function isValid() {
        if (validate) {
            validateErr = (value && validate(value)) || '';
            ref?.setCustomValidity(validateErr);
        }
        let validity = ref?.validity;
        if (validity) {
            isError = !validity.valid;
            return validity.valid;
        }
        isError = false;
        return true;
    }
</script>

<div class="grid w-full gap-1.5" style:max-width={width !== 'inherit' ? width : undefined}>
    {#if label}
        <Label for={id}>{label}{#if required}<span class="text-destructive">*</span>{/if}</Label>
    {/if}
    <!-- svelte-ignore a11y_click_events_have_key_events, a11y_no_static_element_interactions -->
    <div
        class="border-input relative flex min-h-9 cursor-text flex-wrap items-center gap-1.5 overflow-auto rounded-3xl border bg-white px-3 py-1.5 transition-[box-shadow,border-color] dark:border-foreground/20 dark:bg-foreground/[0.07] {focused
            ? 'border-ring ring-ring/30 ring-3'
            : ''} {isError ? 'border-destructive' : ''}"
        onfocusin={() => (focused = true)}
        onfocusout={(ev) => {
            if (!ev.currentTarget.contains(ev.relatedTarget as Node | null)) focused = false;
        }}
        style:max-height={maxHeightList}
        title={disabled ? undefined : pasteHint}
        onclick={() => ref?.focus()}
    >
        {#each values as v (v)}
            <Badge variant="secondary" class="gap-1 pr-1 {chipClass}">
                {v}
                <button type="button" class="hover:text-destructive rounded-full" aria-label="remove {v}" onclick={() => deleteValue(v)}>
                    <X class="size-3" />
                </button>
            </Badge>
        {/each}
        {#if !focused && values.length === 0}
            <span class="text-muted-foreground text-sm">{placeholder || 'Click to add'}</span>
        {/if}
        <input
            bind:this={ref}
            type={typ}
            {id}
            {name}
            {list}
            bind:value
            autocomplete="off"
            title={errMsg}
            aria-label={label || placeholder}
            {placeholder}
            {disabled}
            required={required && values.length < 1}
            maxlength={maxLength || undefined}
            min={min || undefined}
            max={max || undefined}
            {pattern}
            class="placeholder:text-muted-foreground bg-transparent text-sm outline-none {focused ? 'min-w-24 flex-1' : 'pointer-events-none absolute size-0 opacity-0'}"
            {onkeydown}
            {onpaste}
            oninput={() => {
                rejected = [];
                isValid();
                onInput?.(value);
            }}
            oninvalid={(ev) => {
                ev.preventDefault();
                isError = true;
            }}
            onblur={() => {
                isValid();
                onBlur?.();
                handleOnEnter();
            }}
        />
        {#if datalist && datalist.length > 1}
            <datalist id={idDatalist}>
                {#each datalist as v (v)}
                    <option value={v}></option>
                {/each}
            </datalist>
        {/if}
    </div>
    {#if rejected.length > 0}
        <div class="text-destructive grid gap-0.5 text-xs" role="alert">
            <p class="font-medium">{rejected.length} not added, {added} added:</p>
            <ul class="list-disc pl-4">
                {#each rejected as r (r.value)}
                    <li class="break-all"><span class="font-mono">{r.value}</span> — {r.reason}</li>
                {/each}
            </ul>
        </div>
    {/if}
    {#if isError}
        <p class="text-destructive text-xs" aria-live="assertive">{validateErr || errMsg || t.common.invalidInput}</p>
    {/if}
</div>
