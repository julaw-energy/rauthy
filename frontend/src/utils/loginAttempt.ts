// FORK: one PKCE verifier per login attempt.
//
// `localStorage` is shared by all tabs and had a single slot for the verifier, so a second login started while a
// first login page was still open (another tab, an idle tab that lost its session) overwrote it: the first login
// then ended in `invalid_grant` ("code_verifier does not match the challenge").
// The id of the attempt travels in `state` (`admin~<id>`); the callback splits it off again, so the routing on the
// plain state (`account`, `device?code=...`) stays as it was.

/** Same value as `PKCE_VERIFIER` in `constants.ts`: the old single slot, kept as a fallback. */
const LEGACY_KEY = 'pkce_verifier';
const ATTEMPT_PREFIX = `${LEGACY_KEY}:`;
const SEP = '~';
const MAX_AGE_MS = 60 * 60 * 1000;

function newId() {
    const bytes = new Uint8Array(9);
    crypto.getRandomValues(bytes);
    // base64url: letters, digits, `-` and `_`; no `~`, so the separator stays unambiguous
    return btoa(String.fromCharCode(...bytes)).replaceAll('+', '-').replaceAll('/', '_');
}

function prune() {
    const now = Date.now();
    for (const key of Object.keys(localStorage)) {
        if (!key.startsWith(ATTEMPT_PREFIX)) continue;
        try {
            const t = JSON.parse(localStorage.getItem(key) || '{}').t;
            if (typeof t !== 'number' || now - t > MAX_AGE_MS) localStorage.removeItem(key);
        } catch {
            localStorage.removeItem(key);
        }
    }
}

/** Saves the verifier of a login attempt (and in the old slot) and returns the id to append to `state`. */
export function savePkceAttempt(verifier: string) {
    prune();
    const id = newId();
    localStorage.setItem(ATTEMPT_PREFIX + id, JSON.stringify({ v: verifier, t: Date.now() }));
    // the registration with a provider still reads the old slot
    localStorage.setItem(LEGACY_KEY, verifier);
    return id;
}

export const withAttempt = (state: string, attempt: string) => `${state}${SEP}${attempt}`;

/** `admin~Abc` -> the plain state and the attempt id (an empty id for a state without one). */
export function splitLoginState(state: string | null | undefined) {
    const s = state || '';
    const at = s.lastIndexOf(SEP);
    return at < 0 ? { state: s, attempt: '' } : { state: s.slice(0, at), attempt: s.slice(at + 1) };
}

/** The verifier of the attempt the callback belongs to; falls back to the old single slot. */
export function getVerifierForAttempt(attempt: string) {
    if (attempt) {
        try {
            const v = JSON.parse(localStorage.getItem(ATTEMPT_PREFIX + attempt) || '{}').v;
            if (typeof v === 'string' && v) return v;
        } catch {
            // fall through to the old slot
        }
    }
    return localStorage.getItem(LEGACY_KEY) || '';
}

/** Only the verifier of this attempt goes; the ones of other logins in flight stay. */
export function deleteVerifierForAttempt(attempt: string) {
    if (attempt) {
        localStorage.removeItem(ATTEMPT_PREFIX + attempt);
    } else {
        localStorage.removeItem(LEGACY_KEY);
    }
}
