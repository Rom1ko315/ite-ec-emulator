<a id="en"></a>

# The other implementations

**🇬🇧 English** · [🇷🇺 Русский](#ru) · [← README](../README.md)

Three AI models each wrote an emulator of the same firmware, separately. This folder keeps their work.

| Folder | What is inside |
|---|---|
| `astra/`, `fable/` | the code almost as submitted, and the model's own report (in Russian) |
| `opus/` | only the report: the code was tidied up and became the main program, `ec_emulator/` |
| `compare.py` | runs all three under the same conditions and compares them |
| `find_ec.py`, `same_conditions.py` | added for this repository: where the firmware is, and the common surroundings |

The code is kept as evidence of what the models did, so mistakes found later are written down here, not corrected.

**These two know only EC 30A** (BIOS 300): its addresses are written into their scenarios. `compare.py` refuses other versions. The addresses for the others are in [docs/VERSIONS.md](../docs/VERSIONS.md#addresses-en).

## Known mistakes

| Who | Mistake | Does it affect the published results? |
|---|---|---|
| Astra, `cpu.py` | **`divr` and `divsr` with one register for both results.** They must leave the quotient; this core leaves the remainder. Found on 30 December 2026 by running every instruction of the code on all three cores. The firmware has 16 such places, for example at `0x94E0`, where the code divides by 3125 and multiplies by 100 at once: with a remainder that makes no sense. To correct it, write the two results in the opposite order | no: these places are not reached in the runs, and with the correction the result is the same byte for byte |
| Astra, `cpu.py` | `bitc` counts ones instead of "A and not B"; `x11b33` takes one bit instead of 11 | no: this firmware does not use them |
| Astra, `cpu.py` | `push25` does not save r8 | no: the only instruction that would need it is not in the code |
| Fable, `nds.py` | does not know `ifcall`, `clip`, `sva`, `mac64` | no: they are not reached, and the core stops honestly at an unknown instruction |

Mistakes in the made-up surroundings of each model are described in [docs/EXPERIMENT.md](../docs/EXPERIMENT.md).

---

<a id="ru"></a>

# 🇷🇺 Другие реализации

[🇬🇧 English](#en) · **🇷🇺 Русский** · [← README](../README.md#ru)

Три ИИ-модели, каждая отдельно, написали эмулятор одной и той же прошивки. Здесь лежат их работы.

| Папка | Что внутри |
|---|---|
| `astra/`, `fable/` | код почти как был сдан и отчёт самой модели |
| `opus/` | только отчёт: код привели в порядок, и он стал основной программой, `ec_emulator/` |
| `compare.py` | запускает все три при одинаковых условиях и сравнивает |
| `find_ec.py`, `same_conditions.py` | добавлены для репозитория: где лежит прошивка и общее окружение |

Код хранится как свидетельство того, что сделали модели, поэтому найденные позже ошибки записаны здесь, а не исправлены.

**Эти двое знают только EC 30A** (BIOS 300): её адреса вписаны в их сценарии. С другими версиями `compare.py` работать откажется. Адреса для остальных — в [docs/VERSIONS.md](../docs/VERSIONS.md#addresses-ru).

## Известные ошибки

| У кого | Ошибка | Задеты ли опубликованные результаты |
|---|---|---|
| Astra, `cpu.py` | **`divr` и `divsr`, когда для обоих результатов указан один регистр.** Должно остаться частное, а это ядро оставляет остаток. Нашли 30 декабря 2026 года, выполнив каждую команду кода на всех трёх ядрах. В прошивке таких мест 16, например `0x94E0`, где код делит на 3125 и тут же умножает на 100: с остатком это бессмыслица. Чтобы исправить, надо записывать два результата в обратном порядке | нет: в прогонах до этих мест дело не доходит, а с исправлением результат байт в байт тот же |
| Astra, `cpu.py` | `bitc` считает единицы вместо «A и не B»; `x11b33` берёт один бит вместо 11 | нет: этой прошивке они не нужны |
| Astra, `cpu.py` | `push25` не сохраняет r8 | нет: единственной команды, которой это понадобилось бы, в коде нет |
| Fable, `nds.py` | не знает `ifcall`, `clip`, `sva`, `mac64` | нет: до них дело не доходит, а на неизвестной команде ядро честно останавливается |

Ошибки в придуманном окружении каждой модели описаны в [docs/EXPERIMENT.md](../docs/EXPERIMENT.md#ru).
