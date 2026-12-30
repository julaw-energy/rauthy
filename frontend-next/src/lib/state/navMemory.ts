// Remembers where the user was, for the OPEN BROWSER TAB only. `sessionStorage` is private to a tab and
// gone when it closes, so two tabs of the same site never share or overwrite each other's state.
// Used for the last page of each sidebar section and for the selected tab of every tab bar.

const PREFIX = 'rauthy-ui:';

export function memRead(key: string): string | undefined {
    try {
        return sessionStorage.getItem(PREFIX + key) ?? undefined;
    } catch {
        return undefined;
    }
}

export function memWrite(key: string, value: string) {
    try {
        sessionStorage.setItem(PREFIX + key, value);
    } catch {
        // storage blocked: the UI just forgets, nothing else depends on it
    }
}

/** Values that survive a JSON round trip unchanged (no Date, Set, Map, functions). */
export function isPlain(v: unknown): boolean {
    if (v === null || ['string', 'number', 'boolean'].includes(typeof v)) return true;
    if (Array.isArray(v)) return v.every(isPlain);
    if (typeof v === 'object' && Object.getPrototypeOf(v) === Object.prototype) {
        return Object.values(v as object).every(isPlain);
    }
    return false;
}

export function memReadJson<T>(key: string): T | undefined {
    const raw = memRead(key);
    if (!raw) return undefined;
    try {
        return JSON.parse(raw) as T;
    } catch {
        return undefined;
    }
}

export function memWriteJson(key: string, value: unknown) {
    memWrite(key, JSON.stringify(value));
}

/**
 * Brings a scrollable element back to where it was, and remembers where it is. The content often arrives
 * after the element exists, so the position is applied again for a short while until the content is tall
 * enough. Stops as soon as the user scrolls on their own. One passive listener, one write per frame at most.
 */
export function rememberScroll(key: () => string) {
    return (node: HTMLElement) => {
        const k = key();
        let userScrolled = false;
        let frame = 0;
        const target = Number(memRead(`scroll:${k}`) ?? 0);

        let tries = 0;
        let timer: ReturnType<typeof setTimeout> | undefined;
        const apply = () => {
            if (userScrolled || !target) return;
            if (node.scrollHeight - node.clientHeight >= target || tries > 20) {
                node.scrollTop = target;
                return;
            }
            tries++;
            timer = setTimeout(apply, 100);
        };
        apply();

        const onScroll = () => {
            if (frame) return;
            frame = requestAnimationFrame(() => {
                frame = 0;
                // our own restoring also scrolls: only a change away from the target counts as the user
                if (Math.abs(node.scrollTop - target) > 2) userScrolled = true;
                memWrite(`scroll:${k}`, String(Math.round(node.scrollTop)));
            });
        };
        node.addEventListener('scroll', onScroll, { passive: true });
        return () => {
            node.removeEventListener('scroll', onScroll);
            if (timer) clearTimeout(timer);
            if (frame) cancelAnimationFrame(frame);
        };
    };
}
