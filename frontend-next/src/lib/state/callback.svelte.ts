// Was ../frontend/src/global_state/callback.svelte.ts, which upstream removed in v0.38.0. Only this UI uses it.
export type TriggerIndex = 'navMain' | 'navSub' | 'navSubSub';

let _signals: any = $state({});

export function useTrigger() {
    return {
        set(idx: TriggerIndex, callback: (data?: any) => void) {
            _signals[idx] = callback;
        },
        trigger(idx: TriggerIndex, data?: any) {
            _signals[idx]?.(data);
        },
    };
}
