// Run with `pnpm test`.
import assert from 'node:assert/strict';
import { test } from 'node:test';
import { isPreset, modeAfterTab, selectedTabLabel, type GenericMode } from '../src/lib/admin/providers/providerModes.ts';

const generic: GenericMode[] = [
    { mode: 'OIDC', label: 'OIDC' },
    { mode: 'Auto', label: 'Metadata' },
    { mode: 'Custom', label: 'Custom' },
];

test('only GitHub and Google are presets', () => {
    assert.equal(isPreset('GitHub'), true);
    assert.equal(isPreset('Google'), true);
    assert.equal(isPreset('OIDC'), false);
    assert.equal(isPreset('Auto'), false);
    assert.equal(isPreset('Custom'), false);
});

test('a generic mode highlights its own tab, a preset highlights the presets tab', () => {
    assert.equal(selectedTabLabel(generic, 'Auto', 'Presets'), 'Metadata');
    assert.equal(selectedTabLabel(generic, 'Custom', 'Presets'), 'Custom');
    assert.equal(selectedTabLabel(generic, 'GitHub', 'Presets'), 'Presets');
    assert.equal(selectedTabLabel(generic, 'Google', 'Presets'), 'Presets');
});

test('a generic tab selects its mode, also when a preset was active', () => {
    assert.equal(modeAfterTab(generic, 'OIDC', 'Metadata'), 'Auto');
    assert.equal(modeAfterTab(generic, 'Google', 'Custom'), 'Custom');
    assert.equal(modeAfterTab(generic, 'Custom', 'OIDC'), 'OIDC');
});

test('the presets tab starts with GitHub, and keeps a preset that is already chosen', () => {
    assert.equal(modeAfterTab(generic, 'OIDC', 'Presets'), 'GitHub');
    assert.equal(modeAfterTab(generic, 'Custom', 'Presets'), 'GitHub');
    assert.equal(modeAfterTab(generic, 'Google', 'Presets'), 'Google');
});
