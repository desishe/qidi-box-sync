<!-- SPDX-License-Identifier: GPL-3.0-or-later -->
<template>
    <!-- Катушка сбоку: задний диск, намотка цветом слота с бликом и тенью, передний диск со ступицей -->
    <svg viewBox="0 0 64 84" width="48" height="63">
        <defs>
            <clipPath :id="id + '-clip'">
                <path :d="body"></path>
            </clipPath>
            <linearGradient :id="id + '-shade'" x1="0" y1="0" x2="0" y2="1">
                <stop offset="0" stop-color="#000" stop-opacity="0.25"></stop>
                <stop offset="0.22" stop-color="#FFF" stop-opacity="0.35"></stop>
                <stop offset="0.45" stop-color="#FFF" stop-opacity="0"></stop>
                <stop offset="1" stop-color="#000" stop-opacity="0.35"></stop>
            </linearGradient>
            <linearGradient :id="id + '-disc'" x1="0" y1="0" x2="1" y2="0">
                <stop offset="0" stop-color="#5A5A60"></stop>
                <stop offset="1" stop-color="#3A3A40"></stop>
            </linearGradient>
        </defs>
        <ellipse cx="46" cy="42" rx="9" ry="38" fill="#2E2E33" stroke="#6A6A70"></ellipse>
        <!-- Одноцветная: витки - дуги той же кривизны, что правый край намотки -->
        <template v-if="colors.length === 1">
            <path :d="body" :fill="colors[0]"></path>
            <path
                v-for="x in [ 23, 30, 37 ]"
                :key="x"
                :d="'M' + x + ' 9 A8 33 0 0 1 ' + x + ' 75'"
                fill="none"
                stroke="#000"
                stroke-opacity="0.14"
            ></path>
        </template>
        <!-- Многоцветная: по полосе на цвет, полосы изогнуты так же -->
        <g v-else :clip-path="'url(#' + id + '-clip)'">
            <path v-for="( band, i ) in bands" :key="i" :d="band.d" :fill="band.color"></path>
        </g>
        <path :d="body" :fill="'url(#' + id + '-shade)'"></path>
        <ellipse cx="16" cy="42" rx="10" ry="38" :fill="'url(#' + id + '-disc)'" stroke="#7A7A80"></ellipse>
        <ellipse cx="16" cy="42" rx="6" ry="23" fill="none" stroke="#8A8A90" stroke-opacity="0.6"></ellipse>
        <ellipse cx="16" cy="42" rx="3" ry="9" fill="#1B1B1E" stroke="#8A8A90"></ellipse>
    </svg>
</template>

<script>
export default {
    name: 'SpoolIcon',
    props: {
        info: { type: Object },
        dark: { type: Boolean },
    },
    data(){
        return { body: 'M16 9 H46 A8 33 0 0 1 46 75 H16 Z' };
    },
    computed: {
        // Свой id у каждой катушки: при двух копиях панели на странице (одна скрыта) одинаковые id градиентов
        // браузер берет из скрытой копии, и заливка дисков и намотки пропадает
        id(){
            return 'qidi-box-sync-spool-' + this._uid;
        },
        colors(){
            return this.info.present && this.info.colors.length ? this.info.colors : [ this.dark ? '#3A3A40' : '#D6D6D6' ];
        },
        // Намотка видна от 10 до 46 по X (левый край под передним диском)
        bands(){
            const count = this.colors.length;
            return this.colors.map( ( color, i ) => {
                const a = 10 + 36 * i / count;
                const b = 10 + 36 * ( i + 1 ) / count;
                return { color, d: 'M' + a + ' 9 H' + b + ' A8 33 0 0 1 ' + b + ' 75 H' + a + ' A8 33 0 0 0 ' + a + ' 9 Z' };
            } );
        },
    },
}
</script>
