<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Кнопка как у Fluidd (app-btn): залитая btncolor с тенью, главная - цвета темы; неактивная - без тени и цвета.
         Подсказка - пузырьком Vuetify над кнопкой; обертка ловит наведение и у неактивной кнопки -->
    <span
        :style="{ position: 'relative', display: block ? 'block' : 'inline-block' }"
        @mouseenter="hover = true"
        @mouseleave="hover = false"
    >
        <button
            :class="[ 'v-btn', 'v-btn--has-bg', 'v-size--small', theme, disabled ? 'v-btn--disabled' : 'v-btn--is-elevated ' + color, { 'v-btn--block': block } ]"
            :disabled="disabled"
            @click="$emit( 'click' )"
            type="button"
        ><span class="v-btn__content"><slot></slot></span></button>
        <span
            v-if="tip && hover"
            class="v-tooltip__content menuable__content__active"
            style="bottom: calc(100% + 6px); left: 50%; transform: translateX(-50%); width: max-content; max-width: 280px; white-space: normal; z-index: 10"
        >{{ tip }}</span>
    </span>
</template>

<script>
export default {
    name: 'FluiddButton',
    props: {
        color: { type: String, default: 'btncolor' },
        disabled: { type: Boolean },
        block: { type: Boolean },
        tip: { type: String },
    },
    data(){
        return { hover: false };
    },
    computed: {
        theme(){
            return this.$vuetify.theme.dark ? 'theme--dark' : 'theme--light';
        },
    },
}
</script>
