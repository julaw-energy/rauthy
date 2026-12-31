import { useLang } from '$state/language.svelte';
import { en, type TextKey } from './en';
import cs from './langs/cs';
import de from './langs/de';
import es from './langs/es';
import fr from './langs/fr';
import it from './langs/it';
import ja from './langs/ja';
import ko from './langs/ko';
import nb from './langs/nb';
import nl from './langs/nl';
import pl from './langs/pl';
import pt from './langs/pt';
import ru from './langs/ru';
import uk from './langs/uk';
import zh from './langs/zh';

const langs: Record<string, Partial<Record<TextKey, string>>> = {
    cs, de, es, fr, it, ja, ko, nb, nl, pl, pt, ru, uk, zh,
};

/**
 * Fork-owned text lookup. Uses the active UI language and falls back to English for a missing language or key.
 * `vars` replaces `{name}` placeholders.
 */
export function tx(key: TextKey, vars?: Record<string, string | number>): string {
    let s = langs[useLang()]?.[key] ?? en[key];
    if (vars) {
        for (const [k, v] of Object.entries(vars)) {
            s = s.replaceAll(`{${k}}`, String(v));
        }
    }
    return s;
}

export type { TextKey };
