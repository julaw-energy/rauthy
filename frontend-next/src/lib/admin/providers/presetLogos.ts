// Logos for the GitHub and Google presets. Upstream presets only prefill the form, so the login page
// showed no logo for them until someone uploaded one by hand. The files are the official marks, unchanged
// except for the size, on a white circle (Google's guidelines require the "G" on white).
import githubUrl from './preset-logos/github.svg?url';
import googleUrl from './preset-logos/google.svg?url';
import { uploadFile } from '$api/fetch';

export type PresetLogo = 'github' | 'google';

const LOGOS: Record<PresetLogo, { url: string; file: string; type: string }> = {
    github: { url: githubUrl, file: 'github.svg', type: 'image/svg+xml' },
    google: { url: googleUrl, file: 'google.svg', type: 'image/svg+xml' },
};

/** The preset logo for a provider with that name, if there is one. */
export function presetLogoFor(name: string | undefined): PresetLogo | undefined {
    const n = (name ?? '').trim().toLowerCase();
    return n === 'github' || n === 'google' ? n : undefined;
}

/** Small assets are inlined by the build as `data:` URLs, which the page's CSP does not allow `fetch` on. */
async function toBlob(url: string, type: string): Promise<Blob> {
    if (url.startsWith('data:')) {
        const comma = url.indexOf(',');
        const meta = url.slice(5, comma);
        const body = url.slice(comma + 1);
        if (meta.endsWith(';base64')) {
            const bin = atob(body);
            const bytes = new Uint8Array(bin.length);
            for (let i = 0; i < bin.length; i++) bytes[i] = bin.charCodeAt(i);
            return new Blob([bytes], { type });
        }
        return new Blob([decodeURIComponent(body)], { type });
    }
    return (await fetch(url)).blob();
}

/** Uploads the preset logo as the logo of the provider. Returns whether it worked. */
export async function uploadPresetLogo(providerId: string, logo: PresetLogo): Promise<boolean> {
    const l = LOGOS[logo];
    try {
        const blob = await toBlob(l.url, l.type);
        const res = await uploadFile('PUT', `/auth/v1/providers/${providerId}/img`, new File([blob], l.file, { type: l.type }), 'logo');
        return !res.error;
    } catch {
        return false;
    }
}
