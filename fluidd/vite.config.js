// Сборка панели в один файл dist/box.js (на принтере - ~/fluidd/qidi_box_sync/box.js).
// Vue в сборку не входит: шаблоны компилируются здесь в функции render, а работают на Vue самой страницы Fluidd.
import { defineConfig } from 'vite';
import vue from '@vitejs/plugin-vue2';

export default defineConfig({
    plugins: [ vue() ],
    build: {
        outDir: 'dist',
        emptyOutDir: true,
        minify: false,
        lib: {
            entry: 'src/main.js',
            formats: [ 'iife' ],
            name: 'qidiBoxSync',
            fileName: () => 'box.js',
        },
        // Лицензия в начале собранного файла: normalizeComponent попадает в сборку из @vitejs/plugin-vue2,
        // палитра Orca (src/colors/orca.js) - под AGPL. Без минификации: AGPL требует отдавать читаемый исходник
        rollupOptions: {
            output: {
                banner: [
                    '/*!',
                    ' * QIDI Box Sync: Fluidd patch for QIDI Q2 (Box panel, print dialog)',
                    ' * SPDX-License-Identifier: GPL-3.0-or-later AND AGPL-3.0-only',
                    ' *',
                    ' * Includes normalizeComponent from @vitejs/plugin-vue2,',
                    ' * MIT License, Copyright (c) 2019-present, Yuxi (Evan) You and contributors',
                    ' * Includes color names from OrcaSlicer 2.5.2',
                    ' * (resources/web/dialog/ColorPickerDialog/palettes.js, ru translation), AGPL-3.0',
                    ' */',
                ].join( '\n' ),
            },
        },
    },
});
