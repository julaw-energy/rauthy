// The tab and preset rules of the provider type picker, kept out of the component so they can be tested.

export type ProviderMode = 'OIDC' | 'Auto' | 'Custom' | 'GitHub' | 'Google';

export type GenericMode = { mode: ProviderMode; label: string };

export const PRESET_MODES: readonly ProviderMode[] = ['GitHub', 'Google'];

export function isPreset(mode: ProviderMode): boolean {
    return PRESET_MODES.includes(mode);
}

/** The tab that is highlighted: the generic tab of the mode, or the presets tab for a preset. */
export function selectedTabLabel(generic: GenericMode[], value: ProviderMode, presetsLabel: string): string {
    return generic.find(g => g.mode === value)?.label ?? presetsLabel;
}

/**
 * The mode after a tab was clicked. A generic tab selects its mode. The presets tab keeps the current
 * preset, or starts with the first one when a generic mode was active.
 */
export function modeAfterTab(generic: GenericMode[], value: ProviderMode, label: string): ProviderMode {
    const mode = generic.find(g => g.label === label)?.mode;
    if (mode) {
        return mode;
    }
    return isPreset(value) ? value : PRESET_MODES[0];
}
