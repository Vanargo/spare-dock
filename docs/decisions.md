# SD-01 · Существенные решения

Версия 1.0, 15 декабря 2026 года. Пересмотр оформляется новой записью с датой, причиной, затронутыми выводами и необходимыми повторами. Предыдущий протокол сохраняется.

| ID | Принято и почему | Альтернатива и условие пересмотра |
|---|---|---|
| D1 | Архивный выбор с последующим раскрытием. [Ближайшие аналоги](evidence-review.md) уже покрывают доступность и перегрузки. В архиве можно проследить одну ошибку до данных | Работа в реальном времени требует наблюдения задержек, маршрутов и проверки с пользователями |
| D2 | Выбор для всех ситуаций, оценка на общей полной части и [внешние границы](experiment-protocol.md). Отсутствие записи не определяет состояние | Перенос последнего показания вводит недоказанное предположение. Менять правило можно при появлении документированной семантики обновлений |
| D3 | [Логистическая регрессия](https://scikit-learn.org/stable/modules/generated/sklearn.linear_model.LogisticRegression.html) для M4 и M5. Одинаковое семейство, мало параметров при [364 положительных парах](data.md) на первом этапе. Можно отдельно пересчитать каждый балл | Таблица отдельных пар разрежена, у неизвестной пары нет истории. Деревья могут описать нелинейность, но добавляют настройку, нейросеть требует дополнительных оснований. Пересмотр после SD-01 при выявлении устойчивой ошибки |
| D4 | Сравнение по последствиям выбора. Анализ по календарным блокам сохраняет общие события сети. [Метод и пределы](experiment-protocol.md) | Средняя ошибка вероятности сама по себе не даёт число неудачных выборов. Случайное перемешивание строк разрывает хронологию |
| D5 | Python 3.12 x64, стандартные csv, hashlib, datetime и [SQLite](https://docs.python.org/3/library/sqlite3.html), NumPy и scikit-learn. Один локальный процесс, хранение на диске и извлечение по дате. Работает без отдельной службы базы данных | PostgreSQL требует настройки и службы. Загрузка всех CSV как объектов в оперативную память не нужна. Версии пакетов окончательно закрепить после проверки установки в целевой среде |
| D6 | Автономный HTML, встроенные CSS, JavaScript и [SVG](https://developer.mozilla.org/en-US/docs/Web/SVG). Схема станций по координатам, таблица как равноправная альтернатива | Сетевые карты требуют доступа к внешним ресурсам. Уличный маршрут не подтверждён данными. Полный год не встраивать в страницу |
| D7 | Внешний пример с указанием [источника данных и CC BY 4.0](data.md#rights). Для оригинального кода предлагается [MIT](https://choosealicense.com/licenses/mit/) ради простого повторного использования с сохранением уведомления | При публикации проверить зависимости, правообладателя и условия компонентов. До оформления лицензии не обещать разрешение на распространение оригинального кода. См. [GitHub](https://docs.github.com/en/repositories/managing-your-repositorys-settings-and-features/customizing-your-repository/licensing-a-repository) |

## Риски и действия

Подходы [NASA, § 6.4](https://www.nasa.gov/reference/6-4-technical-risk-management/) и [руководства армии США, шаг 7](https://www.asafm.army.mil/portals/72/Documents/CostMaterials/CBA/US%20Army%20CBA%20Guide%20V3.3%20as%20of%2021-JAN-2020.pdf#page=66) применены к наблюдаемым последствиям и чувствительности выбора. Уровень определяется влиянием на результат и возможностью обнаружить ошибку. Вероятности без измерений не назначались.

| Признак | Последствие и уровень | Контроль и остающееся ограничение |
|---|---|---|
| Подмена версии или дубли ключа | Невозможен повтор, критический | V1, остановка. Исчезновение официальной версии может исключить повтор |
| Ответ меняется при перестановке будущих записей | Недействительный прогноз, критический | V2, аннулировать запуск, исправить и повторить с раскрытием нарушения |
| Потеря кандидатов из-за пропусков | Смещение сравнения, высокий | V4, одинаковая выборка и границы, запрет переноса за пределы данных |
| Мало разных исходов или преобладает одна неделя | Нестабильная оценка, высокий | V5, опубликовать неопределённость либо отсутствие основания для вывода |
| Расстояние принимают за маршрут | Ошибка применения, высокий | V6, явное обозначение условного расстояния, отсутствие путевых указаний |
| Внешний запрос или исполнение поля CSV как разметки | Нарушение автономности и целостности, высокий | V6, запрет внешних ресурсов, текстовый вывод, безопасный JSON |
| Недостаток памяти, диска или незавершённая запись | Повреждённый повтор, средний | V7, обработка по частям, новая папка, незавершённый запуск не использовать |
| Публикация локальных путей либо потеря атрибуции | Непригодный выпуск, высокий | V8, проверка содержимого фактического архива до публикации |

### 2026-12-15 · SD-01.1 · Before scoring

The original protocol is retained in Git. In experiment-protocol.md line 36,
`1000/91285 ≈ 0,01096` becomes `1000/91285 ≈ 0,01095` (nearest five decimal places).
The threshold stays at 92 cases. No outcome, hypothesis, period or decision threshold changed.

* Freeze all variants before evaluation. The comparison uses the nearest even rounding of
  distances and model scores. Historical M3 fractions use the same score rounding.
* The omit variant skips May and August where applicable. Closed outcomes are
  unknown only in the open variant. Excluding an anomalous row in the suspect
  variant applies to selection, training and evaluation. C changes also apply to D1/D2.
* The viewer labels training dates separately. January–June have no out-of-sample
  model choices. July–August use development models and September–December use
  final models. Using the final fit on its own training dates would show misleading decisions.
* An optimization failure stops the comparison. The gradient check (maximum
  absolute component below 0.00001 on mean loss) is a numerical guard in addition
  to the solver's convergence check, not an accuracy claim. See
  [scikit-learn 1.7 §1.1.11](https://scikit-learn.org/1.7/modules/linear_model.html#logistic-regression).
* The SQL index points to full original records via month and record number. CSV
  files are retained unchanged, using [Python csv](https://docs.python.org/3.12/library/csv.html)
  and [SQLite](https://docs.python.org/3.12/library/sqlite3.html). The same event
  lookup is avoided in the second count by querying the source index directly.
* Decision criteria and sensitivity follow D4 and the public U.S. Army CBA Guide,
  step 7, cited above. No monetary benefits are inferred. Codex assisted with
  implementation, analysis, testing and documentation. No external replication.

2026-12-15 · SD-01.1, implementation revision 2 before final scoring.
The first development fit finished, then the input check looked for the model
digest at the wrong level in the manifest. No choices were scored. Accept the
two documented inventory layouts, record the origin denominators by hour,
month and station, and repeat the development run from fitting. Equations and
decision criteria are unchanged.

2026-12-15 · SD-01.1, implementation revision 3 before final scoring.
In development the selection function received only current observations but
its caller constructed (and discarded) an outcome table in memory. Give that
caller a separate current-only file to prevent accidental access in later
edits. Rebuild the grids and require identical July–August choices and scores
before the final fit. No change to the protocol.
