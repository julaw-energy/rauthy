/** Shown on hover over a multi value input. */
export const pasteHint =
    'Tip: you can paste a whole list at once, one value per line or separated by commas. Each value is checked.';

const clean = (s: string) => s.replace(/^["'[\s]+|["'\],;\s]+$/g, '');

/**
 * Splits a pasted list into its values: one per line, or separated by tabs, commas or semicolons,
 * with quotes and JSON brackets dropped. A comma inside a URL's query stays part of the URL.
 *
 * Spaces only separate values if every piece is a valid address (URL, e-mail, IP). Otherwise the
 * line stays whole, so junk text is reported as one value and its words are not added one by one.
 */
export function splitValues(text: string, isValid: (value: string) => boolean = () => true): string[] {
    return (
        text
            .split(/[\r\n\t]+/)
            // inside a query a comma belongs to the URL, unless the next URL starts right after it
            .flatMap(line => line.split(line.includes('?') ? /[,;](?=\s*[a-z][a-z0-9+.-]*:\/\/)/i : /[,;]/))
            .map(clean)
            .flatMap(chunk => {
                const pieces = chunk.split(/\s+/).map(clean);
                return pieces.length > 1 && pieces.every(p => /[.:/@]/.test(p) && isValid(p)) ? pieces : [chunk];
            })
            .filter(value => value.length > 0)
    );
}
