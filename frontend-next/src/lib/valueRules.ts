/**
 * What each kind of multi value input accepts, declared once and spread into `InputTags`:
 * `<InputTags {...valueRules.redirectUri(ta)} />`. They mirror the server's checks
 * (`src/api_types`), so a value is refused while typing or pasting instead of on save.
 */
import type { I18nAdmin } from '$i18n/admin/interface';
import { postLogoutRedirectUriShapeErrorMsg, redirectUriShapeErrorMsg } from '$utils/redirectUri';
import {
    PATTERN_CLIENT_REDIRECT_URI,
    PATTERN_CONTACT,
    PATTERN_LINUX_HOSTNAME,
    PATTERN_ORIGIN,
    PATTERN_RESOURCE,
} from '$utils/patterns';

export interface ValueRule {
    errMsg: string;
    pattern?: string;
    validate?: (value: string) => string | undefined;
}

function parse(value: string): URL | undefined {
    try {
        return new URL(value);
    } catch {
        return undefined;
    }
}

/** `scheme://host...`, a bare word or a host without scheme is not enough */
const isAbsoluteUrl = (v: string) => /^[a-z][a-z0-9+.-]*:\/\//i.test(v) && !!parse(v)?.host;

const isEmail = (v: string) => /^[a-z0-9+./-]+@[a-z0-9-]+(\.[a-z0-9-]+)*$/i.test(v);

const isIpv4 = (v: string) => /^((25[0-5]|2[0-4]\d|1\d\d|[1-9]?\d)(\.|$)){4}$/.test(v) && !v.endsWith('.');
const isIpv6 = (v: string) => v.includes(':') && /^[0-9a-f:.]+$/i.test(v) && !!parse(`http://[${v}]`);

const ABSOLUTE_HINT = 'Enter a full address, like https://app.example.com/callback';

// the server's `BLOCKED_REDIRECT_SCHEMES` (`src/api_types/src/cust_validation.rs`), keep in sync
const redirectSchemeError = (v: string) =>
    /^(javascript|data|vbscript|file|ftp):/i.test(v)
        ? 'The schemes javascript, data, vbscript, file and ftp are not allowed'
        : undefined;

export const valueRules = {
    redirectUri: (ta: I18nAdmin): ValueRule => ({
        errMsg: ta.validation.uri,
        pattern: PATTERN_CLIENT_REDIRECT_URI,
        validate: v =>
            redirectSchemeError(v) ??
            redirectUriShapeErrorMsg(v, ta.validation.redirectUri) ??
            (isAbsoluteUrl(v) ? undefined : ABSOLUTE_HINT),
    }),
    postLogoutUri: (ta: I18nAdmin): ValueRule => ({
        errMsg: ta.validation.uri,
        pattern: PATTERN_CLIENT_REDIRECT_URI,
        validate: v =>
            redirectSchemeError(v) ??
            postLogoutRedirectUriShapeErrorMsg(v, ta.validation.redirectUri) ??
            (isAbsoluteUrl(v) ? undefined : ABSOLUTE_HINT),
    }),
    origin: (ta: I18nAdmin): ValueRule => ({ errMsg: ta.validation.origin, pattern: PATTERN_ORIGIN }),
    /** an e-mail address or a web link */
    contact: (): ValueRule => ({
        errMsg: 'Enter an e-mail address or a link starting with https://',
        pattern: PATTERN_CONTACT,
        validate: v =>
            isEmail(v.replace(/^mailto:/, '')) || (/^https?:/i.test(v) && isAbsoluteUrl(v))
                ? undefined
                : 'Not an e-mail address or a link',
    }),
    /** RFC 8707: an absolute URI without a fragment */
    resource: (ta: I18nAdmin): ValueRule => ({
        errMsg: ta.validation.uri,
        pattern: PATTERN_RESOURCE,
        validate: v => (parse(v) && !v.includes('#') ? undefined : ta.validation.uri),
    }),
    /** any identifier, not only URIs */
    audience: (ta: I18nAdmin): ValueRule => ({ errMsg: ta.validation.uri, pattern: PATTERN_RESOURCE }),
    ipAddress: (): ValueRule => ({
        errMsg: 'Not an IP address',
        validate: v => (isIpv4(v) || isIpv6(v) ? undefined : 'Not an IP address'),
    }),
    hostname: (): ValueRule => ({ errMsg: 'Not a valid host name', pattern: PATTERN_LINUX_HOSTNAME }),
};
