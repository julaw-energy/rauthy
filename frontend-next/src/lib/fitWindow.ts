/**
 * Attachment: gives the node what is left of the window below its own top, so that only its content
 * scrolls and what frames it (toolbar, pagination) stays in view. On very short windows it keeps
 * `MIN_HEIGHT` and the page scrolls instead.
 */
const MIN_HEIGHT = 360;

/** `reserve`: what the page needs below the node (padding of the frames around it) */
export function fitWindow(property: 'height' | 'max-height', reserve = 17) {
    return (node: HTMLElement) => {
        const fit = () => {
            // a sheet or dialog does not move with the page
            const fixed = node.closest('[data-slot=sheet-content], [data-slot=dialog-content]');
            const top = node.getBoundingClientRect().top + (fixed ? 0 : window.scrollY);
            node.style.setProperty(property, `${Math.max(MIN_HEIGHT, window.innerHeight - top - reserve)}px`);
        };
        // also when something above appears or goes away (a banner, an error)
        const observer = new ResizeObserver(fit);
        observer.observe(document.body);
        window.addEventListener('resize', fit);
        return () => {
            observer.disconnect();
            window.removeEventListener('resize', fit);
            // switched off (a phone layout, where the page scrolls): a left-over cap would clip the content
            node.style.removeProperty(property);
        };
    };
}
