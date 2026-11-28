<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Окно выбора цвета по образцу OrcaSlicer: именованные цвета группами, поле насыщенности и яркости,
         полоса оттенка, код, R G B, H S L, недавние. Прозрачности и градиентов нет: слот хранит один цвет R G B -->
    <div>
        <!-- Щелчок мимо окна - закрыть, как «Отмена» -->
        <div style="position: fixed; top: 0; right: 0; bottom: 0; left: 0; z-index: 20" @click="$emit( 'cancel' )"></div>
        <!-- Окно закреплено на экране: иначе его обрезает край карточки Fluidd (overflow: hidden) -->
        <div
            :class="theme"
            :style="{ position: 'fixed', top: at.top + 'px', left: at.left + 'px', zIndex: 21, gap: '16px', width: '568px', maxWidth: 'calc(100vw - 16px)' }"
            class="v-sheet rounded elevation-8 pa-3 d-flex flex-wrap"
        >
            <div class="d-flex flex-column" style="width: 256px">
                <div style="height: 270px; overflow-y: auto">
                    <div
                        v-for="( p, i ) in groups[ group ].list"
                        :key="i"
                        :style="{ gap: '8px', cursor: 'pointer', height: '24px', background: p.color === hex ? 'rgba(128, 128, 128, 0.25)' : 'transparent' }"
                        @click="pick( p.color )"
                        class="d-flex align-center px-1 rounded text-body-2"
                    >
                        <div class="rounded-sm" :style="{ width: '14px', height: '14px', background: '#' + p.color, border: '1px solid rgba(128, 128, 128, 0.5)', flex: 'none' }"></div>
                        <span class="text-truncate">{{ colorName( p ) }}</span>
                    </div>
                </div>
                <select
                    v-model="group"
                    :class="theme"
                    class="v-sheet v-sheet--outlined rounded px-2 py-1 mt-2 text-body-2"
                    style="width: 100%; color: inherit; background: transparent; appearance: auto"
                >
                    <option v-for="( g, key ) in groups" :key="key" :value="key" :style="option">{{ g.title }}</option>
                </select>
            </div>
            <div style="width: 264px">
                <!-- Поле: по горизонтали насыщенность, по вертикали яркость -->
                <div
                    :style="{
                        position: 'relative',
                        height: '150px',
                        cursor: 'crosshair',
                        touchAction: 'none',
                        backgroundColor: 'hsl(' + hsv.h + ', 100%, 50%)',
                        backgroundImage: 'linear-gradient(to top, #000, transparent), linear-gradient(to right, #FFF, transparent)',
                    }"
                    @pointerdown="drag( $event, ( x, y ) => hsv = Object.assign( {}, hsv, { s: x, v: 1 - y } ) )"
                    class="rounded"
                >
                    <div :style="marker( hsv.s * 100 + '%', ( 1 - hsv.v ) * 100 + '%' )"></div>
                </div>
                <!-- Полоса оттенка -->
                <div
                    :style="{
                        position: 'relative',
                        height: '12px',
                        cursor: 'pointer',
                        touchAction: 'none',
                        background: 'linear-gradient(to right, #F00, #FF0, #0F0, #0FF, #00F, #F0F, #F00)',
                    }"
                    @pointerdown="drag( $event, ( x ) => hsv = Object.assign( {}, hsv, { h: x * 360 } ) )"
                    class="rounded mt-3"
                >
                    <div :style="marker( hsv.h / 3.6 + '%', '50%' )"></div>
                </div>
                <div class="d-flex align-center mt-3" style="gap: 8px">
                    <div class="rounded" :style="{ width: '36px', height: '28px', background: '#' + hex, border: '1px solid rgba(128, 128, 128, 0.5)', flex: 'none' }"></div>
                    <span class="text-body-2">#</span>
                    <input
                        :class="theme"
                        :value="hex"
                        @change="setHex"
                        class="v-sheet v-sheet--outlined rounded text-body-2 px-2"
                        style="width: 96px; color: inherit; padding: 2px 0; font-family: monospace"
                        maxlength="7"
                    >
                </div>
                <div class="d-flex mt-2" style="gap: 4px">
                    <div v-for="f in fields" :key="f.label" class="text-center">
                        <input
                            :class="theme"
                            :value="Math.round( f.value )"
                            :max="f.max"
                            @change="f.set( Math.min( f.max, Math.max( 0, Number( $event.target.value ) || 0 ) ) )"
                            class="v-sheet v-sheet--outlined rounded text-body-2 text-center"
                            style="width: 40px; color: inherit; padding: 2px 0"
                            type="number"
                            min="0"
                        >
                        <div class="text-caption text--secondary">{{ f.label }}</div>
                    </div>
                </div>
                <template v-if="recent.length">
                    <div class="text-caption text--secondary mt-2">{{ $t( 'qidi_box_sync.recent' ) }}</div>
                    <div class="d-flex flex-wrap mt-1" style="gap: 4px">
                        <div
                            v-for="c in recent"
                            :key="c"
                            :title="'#' + c"
                            :style="{ width: '20px', height: '20px', background: '#' + c, cursor: 'pointer', border: '1px solid rgba(128, 128, 128, 0.5)' }"
                            @click="pick( c )"
                            class="rounded"
                        ></div>
                    </div>
                </template>
                <div class="d-flex justify-end mt-3" style="gap: 8px">
                    <FluiddButton @click="ok" color="primary">{{ $t( 'qidi_box_sync.ok' ) }}</FluiddButton>
                    <FluiddButton @click="$emit( 'cancel' )">{{ $t( 'qidi_box_sync.cancel' ) }}</FluiddButton>
                </div>
            </div>
        </div>
    </div>
</template>

<script>
import { hexToRgb, rgbToHex, rgbToHsv, hsvToRgb, rgbToHsl, hslToRgb, recentColors, rememberColor } from '../colors/convert';
import { PALETTE } from '../colors/qidi';
import { ORCA_BASIC, ORCA_PALETTE } from '../colors/orca';

import FluiddButton from './FluiddButton.vue';

export default {
    name: 'ColorPicker',
    components: {
        FluiddButton,
    },
    props: {
        color: { type: String },
        anchor: { type: HTMLElement },
        dark: { type: Boolean },
        primary: { type: String },
    },
    data(){
        return {
            hsv: rgbToHsv( hexToRgb( this.color ) ),
            group: 'screen',
            at: { top: 0, left: 0 },
            recent: recentColors(),
        };
    },
    mounted(){
        this.place();
        this.onScroll = () => this.place();
        window.addEventListener( 'scroll', this.onScroll, true );
        window.addEventListener( 'resize', this.onScroll );
    },
    beforeDestroy(){
        window.removeEventListener( 'scroll', this.onScroll, true );
        window.removeEventListener( 'resize', this.onScroll );
    },
    computed: {
        theme(){
            return this.dark ? 'theme--dark' : 'theme--light';
        },
        option(){
            return { background: this.dark ? '#2A2A2E' : '#FFFFFF' };
        },
        groups(){
            return {
                screen: { title: this.$t( 'qidi_box_sync.screenColors' ), list: PALETTE },
                basic: { title: this.$t( 'qidi_box_sync.basicColors' ), list: ORCA_BASIC },
                orca: { title: this.$t( 'qidi_box_sync.orcaColors' ), list: ORCA_PALETTE },
            };
        },
        rgb(){
            return hsvToRgb( this.hsv );
        },
        hex(){
            return rgbToHex( this.rgb );
        },
        fields(){
            const rgb = this.rgb;
            const hsl = rgbToHsl( rgb );
            return [
                { label: 'R', value: rgb[0], max: 255, set: ( v ) => this.setRgb( [ v, rgb[1], rgb[2] ] ) },
                { label: 'G', value: rgb[1], max: 255, set: ( v ) => this.setRgb( [ rgb[0], v, rgb[2] ] ) },
                { label: 'B', value: rgb[2], max: 255, set: ( v ) => this.setRgb( [ rgb[0], rgb[1], v ] ) },
                { label: 'H', value: hsl.h, max: 360, set: ( v ) => this.setRgb( hslToRgb( Object.assign( {}, hsl, { h: v } ) ) ) },
                { label: 'S', value: hsl.s * 100, max: 100, set: ( v ) => this.setRgb( hslToRgb( Object.assign( {}, hsl, { s: v / 100 } ) ) ) },
                { label: 'L', value: hsl.l * 100, max: 100, set: ( v ) => this.setRgb( hslToRgb( Object.assign( {}, hsl, { l: v / 100 } ) ) ) },
            ];
        },
    },
    methods: {
        // Под образцом цвета, а если снизу не помещается - над ним; при прокрутке переставляем
        place(){
            if( !this.anchor ){
                return;
            }
            const r = this.anchor.getBoundingClientRect();
            const height = 370;
            this.at = {
                top: r.bottom + 6 + height > window.innerHeight ? Math.max( 8, r.top - 6 - height ) : r.bottom + 6,
                left: Math.max( 8, Math.min( r.left, window.innerWidth - 584 ) ),
            };
        },
        // Ахроматичный цвет теряет оттенок - оставляем прежний, чтобы полоса оттенка не прыгала
        setRgb( rgb ){
            const next = rgbToHsv( rgb );
            this.hsv = next.s ? next : Object.assign( next, { h: this.hsv.h } );
        },
        pick( color ){
            this.setRgb( hexToRgb( color ) );
        },
        setHex( e ){
            const value = e.target.value.replace( '#', '' ).trim().toUpperCase();
            if( /^[0-9A-F]{6}$/.test( value ) ){
                this.pick( value );
            } else {
                e.target.value = this.hex;
            }
        },
        // Перетаскивание мышью или пальцем по полю и полосе
        drag( e, apply ){
            const el = e.currentTarget;
            const move = ( ev ) => {
                const r = el.getBoundingClientRect();
                apply( Math.min( 1, Math.max( 0, ( ev.clientX - r.left ) / r.width ) ), Math.min( 1, Math.max( 0, ( ev.clientY - r.top ) / r.height ) ) );
            };
            el.setPointerCapture( e.pointerId );
            move( e );
            el.onpointermove = move;
            el.onpointerup = () => {
                el.onpointermove = null;
                el.onpointerup = null;
            };
        },
        marker( left, top ){
            return {
                position: 'absolute',
                left,
                top,
                width: '12px',
                height: '12px',
                borderRadius: '50%',
                border: '2px solid #FFFFFF',
                boxShadow: '0 0 0 1px rgba(0, 0, 0, 0.6)',
                transform: 'translate(-50%, -50%)',
                pointerEvents: 'none',
            };
        },
        // В русском интерфейсе у цветов экрана английское название - в скобках
        colorName( p ){
            const locale = this.$i18n.locale === 'ru' ? 'ru' : 'en';
            return locale === 'ru' && this.group === 'screen' ? p.ru + ' (' + p.en + ')' : p[ locale ];
        },
        ok(){
            rememberColor( this.hex );
            this.$emit( 'ok', this.hex );
        },
    },
}
</script>
