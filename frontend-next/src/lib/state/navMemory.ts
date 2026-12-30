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
