<script lang="ts">
    import { onMount } from 'svelte';
    import Argon2Utility from '$lib5/admin/config/argon2/Argon2Utility.svelte';
    import { fetchGet } from '$api/fetch';
    import type { Argon2ParamsResponse, LoginTimeResponse } from '$api/types/login_times.ts';
    import { useI18nAdmin } from '$state/i18n_admin.svelte';
    import { useI18n } from '$state/i18n.svelte';
    import FormSection from '$lib5/FormSection.svelte';
    import Expandable from '$lib5/Expandable.svelte';

    let ta = useI18nAdmin();
    let t = useI18n();

    let params: undefined | Argon2ParamsResponse = $state();
    let loginTime: undefined | number = $state();
    let numCpus: undefined | number = $state();

    onMount(async () => {
        let res = await fetchGet<LoginTimeResponse>('/auth/v1/login_time');
        if (res.body) {
            params = res.body.argon2_params;
            loginTime = res.body.login_time;
            numCpus = res.body.num_cpus;
        } else {
            console.error(res.error);
        }
    });
</script>

<div class="grid max-w-3xl gap-4">
    <h2 class="text-xl font-semibold">Argon2ID - Password Hashing</h2>

    <FormSection title={ta.docs.hashing.currValuesHead} desc={ta.docs.hashing.currValues1}>
        <div class="grid gap-2 sm:grid-cols-2">
            <div class="bg-muted/40 rounded-lg border p-3">
                <div class="text-muted-foreground text-xs">m_cost</div>
                <div class="font-mono text-sm font-semibold">{params?.m_cost} kB</div>
            </div>
            <div class="bg-muted/40 rounded-lg border p-3">
                <div class="text-muted-foreground text-xs">p_cost</div>
                <div class="font-mono text-sm font-semibold">{params?.p_cost} threads</div>
            </div>
            <div class="bg-muted/40 rounded-lg border p-3">
                <div class="text-muted-foreground text-xs">t_cost</div>
                <div class="font-mono text-sm font-semibold">{params?.t_cost}</div>
            </div>
            <div class="bg-muted/40 rounded-lg border p-3">
                <div class="text-muted-foreground text-xs">Login Time</div>
                <div class="font-mono text-sm font-semibold">{loginTime} ms</div>
            </div>
            <div class="bg-muted/40 rounded-lg border p-3 sm:col-span-2">
                <div class="text-muted-foreground text-xs">{ta.docs.hashing.currValuesThreadsAccess}</div>
                <div class="font-mono text-sm font-semibold">{numCpus}</div>
            </div>
        </div>
        <p class="text-muted-foreground text-sm">{ta.docs.hashing.currValuesNote}</p>
    </FormSection>

    <FormSection title={ta.docs.hashing.utilityHead}>
        <p class="text-muted-foreground text-sm">{ta.docs.hashing.utility1}</p>
        <p class="text-muted-foreground text-sm">{@html ta.docs.hashing.utility2}</p>
        {#if params}
            <Argon2Utility {params} />
        {/if}
    </FormSection>

    <div class="rounded-xl border p-2">
        <Expandable>
            {#snippet summary()}{t.common.details}{/snippet}
            {#snippet details()}
                <div class="grid gap-3 p-1">
                    <p class="text-muted-foreground text-sm">{ta.docs.hashing.pUtility}</p>
                    <p class="text-sm">
                        <b>{ta.docs.hashing.tune}</b><br />
                        {ta.docs.hashing.pTune}
                    </p>
                    <p class="text-muted-foreground text-sm">{ta.docs.hashing.pDetails}</p>
                    <div class="bg-card rounded-xl border p-4 text-sm">
                        <b>m_cost</b>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.mCost1}</p>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.mCost2}</p>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.mCost3}</p>
                    </div>
                    <div class="bg-card rounded-xl border p-4 text-sm">
                        <b>p_cost</b>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.pCost1}</p>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.pCost2}</p>
                    </div>
                    <div class="bg-card rounded-xl border p-4 text-sm">
                        <b>t_cost</b>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.tCost1}</p>
                        <p class="text-muted-foreground mt-1">{@html ta.docs.hashing.tCost2}</p>
                    </div>
                    <h4 class="text-base font-semibold">{ta.docs.hashing.loginTimeHead}</h4>
                    <p class="text-muted-foreground text-sm">{ta.docs.hashing.loginTime1}</p>
                    <p class="text-muted-foreground text-sm">{ta.docs.hashing.loginTime2}</p>
                </div>
            {/snippet}
        </Expandable>
    </div>
</div>
