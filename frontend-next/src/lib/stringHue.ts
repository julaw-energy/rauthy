/** A hue from a string, always the same for the same input. Only the first 5 characters count. */
export function stringHue(s: string) {
    let hues = [1, 255, 3, 13, 19];

    for (let i = 0; i < 5; i++) {
        let code = s.charCodeAt(i);
        if (code) {
            hues[i] = code;
        } else {
            break;
        }
    }

    return (hues[0] * (64 + hues[1]) + 4 * hues[0] + (hues[2] * hues[3] - hues[4])) % 360;
}
