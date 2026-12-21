function transactionPracticeHTML(){
 return `<section class="tl-lab"><h4>Практика: настоящая транзакция SQLite</h4>
 <p>Запусти пример локально из клонированного репозитория. Python использует встроенный sqlite3, создаёт временный файл базы и два отдельных соединения.</p>
 <pre>python examples/bank_transaction.py</pre>
 <p><a href="https://github.com/malevih/arch-navigator/blob/main/examples/bank_transaction.py" target="_blank" rel="noopener noreferrer">Открыть полный исходный код</a></p>
 <ol class="tl-runtime-instructions"><li>Предскажи, что прочитает второе соединение после первой проводки, пока COMMIT ещё не выполнен.</li><li>Сравни initial, during и after_rollback: остались ли половинчатые изменения?</li><li>Сравни after_commit: A=7000, B=5000, T1 posted, две проводки. Проверь сумму изменений.</li></ol>
 <p class="mut">Это настоящий тест SQLite, а не PostgreSQL и не банковский API. Он демонстрирует rollback и видимость в данном сценарии; не тестирует сбой питания, конкурентные списания или внешние действия.</p></section>`;
}
