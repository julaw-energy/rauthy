<script lang="ts">
    import type { Snippet } from 'svelte';
    import { Switch } from '$lib/components/ui/switch';
    import { Label } from '$lib/components/ui/label';

    let {
        checked = $bindable(false),
        disabled,
        ariaLabel = '',
        name = '',
        labelWidth,
        children,
    }: {
        checked: boolean;
        disabled?: boolean;
        ariaLabel: string;
        name?: string;
        labelWidth?: string;
        children: Snippet;
    } = $props();
</script>

<!-- overflow-x-clip: the switch has an invisible touch area that reaches 12px past its button; at the right edge of a
     scrolling box it created a horizontal scrollbar (pseudo elements are not seen by a bounding-box scan) -->
<div class="flex items-center gap-3 overflow-x-clip">
    <!-- the fixed label width only where there is room: on a phone it pushed the switch out of its box -->
    <Label class="min-w-0 font-normal {labelWidth ? 'sm:min-w-[var(--label-w)]' : ''}" style={labelWidth ? `--label-w:${labelWidth}` : undefined}>
        {@render children()}
    </Label>
    <!-- the switch renders a hidden checkbox next to its button: as a flex item of the row it added a gap and
         pushed the row 13px past its box -->
    <div class="relative shrink-0">
        <Switch bind:checked {name} {disabled} aria-label={ariaLabel} />
    </div>
</div>
