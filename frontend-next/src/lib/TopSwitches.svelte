<!-- Theme and language switch in the top right corner of the login and the other public pages, theme first. -->
<script lang="ts">
    import ThemeSwitch from '$lib5/ThemeSwitch.svelte';
    import LangSelector from '$lib5/LangSelector.svelte';
</script>

<div class="absolute top-2 right-2 z-10 flex items-center gap-1">
    <ThemeSwitch />
    <LangSelector />
</div>
