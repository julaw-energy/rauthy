import { useLang } from '$state/language.svelte';
import { en, type TextKey } from './en';

type Dict = Partial<Record<TextKey, string>>;

// One chunk per language: only the active one is downloaded. English is bundled and the fallback.
const loaders = import.meta.glob<{ default: Dict }>('./langs/*.ts');

// A language change reloads the page, so a single dictionary per page load is enough.
let dict: Dict = {};

/**
 * Loads the dictionary of the active language. Must be awaited before anything renders, because `tx()` is synchronous.
 * A missing language or a failed download keeps English.
 */
export async function loadText(lang: string = useLang()): Promise<void> {
    const load = loaders[`./langs/${lang}.ts`];
    if (!load) return;
    try {
        dict = (await load()).default;
    } catch (e) {
        console.error('could not load the translations for', lang, e);
    }
}

/**
 * Fork-owned text lookup. Uses the active UI language and falls back to English for a missing language or key.
 * `vars` replaces `{name}` placeholders.
 */
export function tx(key: TextKey, vars?: Record<string, string | number>): string {
    let s = dict[key] ?? en[key];
    if (vars) {
        for (const [k, v] of Object.entries(vars)) {
            s = s.replaceAll(`{${k}}`, String(v));
        }
    }
    return s;
}

export type { TextKey };
