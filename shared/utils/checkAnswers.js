/**
 * Проверка ответов в инпутах worksheet-страниц.
 *
 * Использование на странице:
 *   <input class="answer-input" data-answer="visited">
 *   <input class="answer-input" data-answer="has already finished|already finished">  // варианты через |
 *   <script src="../shared/utils/checkAnswers.js"></script>
 *   <script>setupAnswerCheckers();</script>
 *
 * Ответ считается верным при точном совпадении (без учёта регистра,
 * пробелов и знаков препинания в конце). Пустой инпут — нейтральное
 * состояние. Стили .answer-correct / .answer-incorrect лежат в
 * ../shared/styles/check.css.
 */
(function () {
    'use strict';

    function normalize(value) {
        return value
            .toLowerCase()
            .replace(/[.,!?;:]+/g, '')
            .replace(/\s+/g, ' ')
            .trim();
    }

    function checkInput(input) {
        var expected = input.dataset.answer.split('|').map(normalize);
        var given = normalize(input.value);
        input.classList.remove('answer-correct', 'answer-incorrect');
        if (!given) {
            return; // пустой инпут — нейтрально
        }
        input.classList.add(expected.indexOf(given) !== -1
            ? 'answer-correct'
            : 'answer-incorrect');
    }

    /**
     * Подключает проверку ко всем инпутам с data-answer.
     * Проверка срабатывает по мере ввода и при потере фокуса.
     */
    function setupAnswerCheckers(options) {
        options = options || {};
        var selector = options.selector || 'input[data-answer]';
        document.querySelectorAll(selector).forEach(function (input) {
            input.addEventListener('change', function () { checkInput(input); });
            input.addEventListener('blur', function () { checkInput(input); });
        });
    }

    window.setupAnswerCheckers = setupAnswerCheckers;
    window.checkInput = checkInput;
})();
