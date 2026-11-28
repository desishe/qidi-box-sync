<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <div
        class="rounded-lg pa-2 text-center"
        :style="{
            width: '88px',
            cursor: 'pointer',
            border: '1px solid ' + ( active ? primary : 'transparent' ),
            background: active ? ( dark ? 'rgba(255, 255, 255, 0.05)' : 'rgba(0, 0, 0, 0.04)' ) : 'transparent',
            opacity: info.present ? 1 : 0.5,
        }"
        @click="$emit( 'select', info.n )"
    >
        <!-- Метка слота кружком; слот, чей пруток в голове, - залит цветом темы -->
        <div
            class="d-inline-flex align-center justify-center rounded-circle text-caption font-weight-medium"
            :style="{
                minWidth: '28px',
                height: '28px',
                padding: '0 6px',
                border: '1px solid ' + ( info.loaded ? primary : 'currentColor' ),
                background: info.loaded ? primary : 'transparent',
                color: info.loaded ? '#FFFFFF' : 'inherit',
            }"
        >{{ info.n === 16 ? 'R' : label }}</div>
        <div class="my-1">
            <SpoolIcon :info="info" :dark="dark" />
        </div>
        <!-- Производитель и пластик - двумя строками: в узкой колонке главной одной строкой они обрезаются -->
        <div class="text-caption text-truncate">{{ info.present ? info.vendor || '?' : $t( 'qidi_box_sync.empty' ) }}</div>
        <div class="text-caption font-weight-bold text-truncate">{{ info.present ? info.filament || '?' : '' }}</div>
        <!-- Код - в сведениях о выбранном слоте, в плитке ему не хватает места -->
        <div class="text-caption text--secondary text-truncate">{{ info.present ? info.type : '' }}</div>
    </div>
</template>

<script>
import { slotLabel } from '../printer';

import SpoolIcon from './SpoolIcon.vue';

export default {
    name: 'BoxSlot',
    components: {
        SpoolIcon,
    },
    props: {
        info: { type: Object },
        active: { type: Boolean },
        dark: { type: Boolean },
        primary: { type: String },
    },
    computed: {
        label(){
            return slotLabel( this.info.n, this );
        },
    },
}
</script>
