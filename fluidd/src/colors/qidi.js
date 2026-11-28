// SPDX-License-Identifier: GPL-3.0-or-later
// Палитра экрана: 24 цвета зашиты в qidiclient, в пяти цветах она расходится с [colordict] таблицы
// officiall_filas_list.cfg (docs/fluidd_fix/print_dialog.md, раздел 6). Названий у QIDI нет: английские - по номерам
// цветов из таблицы SimplyPrint (help.simplyprint.io, «The QIDI material standard»), русские - свои;
// в русском интерфейсе английское пишется в скобках.
export const PALETTE = [
    { color: 'FAFAFA', ru: 'Белый', en: 'White' },
    { color: '060606', ru: 'Чёрный', en: 'Black' },
    { color: 'D9E3ED', ru: 'Светло-серый', en: 'Silver' },
    { color: '5CF30E', ru: 'Салатовый', en: 'Neon Green' },
    { color: '63E492', ru: 'Мятный', en: 'Mint' },
    { color: '2850FF', ru: 'Синий', en: 'Blue' },
    { color: 'FF98FE', ru: 'Розовый', en: 'Pink' },
    { color: 'DFD628', ru: 'Жёлтый', en: 'Yellow' },
    { color: '228332', ru: 'Зелёный', en: 'Green' },
    { color: '99DEFF', ru: 'Голубой', en: 'Light Blue' },
    { color: '1714B0', ru: 'Тёмно-синий', en: 'Deep Blue' },
    { color: 'CEC0FE', ru: 'Сиреневый', en: 'Lavender' },
    { color: 'CADF4B', ru: 'Жёлто-зелёный', en: 'Lime' },
    { color: '1353AB', ru: 'Кобальт', en: 'Royal Blue' },
    { color: '5EA9FD', ru: 'Васильковый', en: 'Sky Blue' },
    { color: 'A878FF', ru: 'Фиолетовый', en: 'Purple' },
    { color: 'FF7174', ru: 'Коралловый', en: 'Coral' },
    { color: 'FF362D', ru: 'Красный', en: 'Red' },
    { color: 'E2DFCD', ru: 'Бежевый', en: 'Beige' },
    { color: '898F8B', ru: 'Серый', en: 'Medium Gray' },
    { color: '6E3812', ru: 'Коричневый', en: 'Brown' },
    { color: 'CAC59F', ru: 'Хаки', en: 'Khaki' },
    { color: 'F28636', ru: 'Оранжевый', en: 'Orange' },
    { color: 'B87F2B', ru: 'Тёмно-оранжевый', en: 'Dark Orange' },
];
