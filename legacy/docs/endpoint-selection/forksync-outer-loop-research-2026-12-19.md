# ForkSync: выбор endpoint по архитектурной истории OpenCode
19 декабря 2026. Исследование и проект внешнего цикла; не утверждённая реализация.

## Решение
Оптимизировать стоимость получения следующего **полезного принятого состояния всего форка**, а не число коммитов или вероятность формального ACCEPT. Начинать с конечной архитектуры видимого целевого диапазона: найти владельцев обязательных функций там, затем выбрать один целостный и посильный E. Не переносить fork delta в исчезающего владельца, если следующий переход уже доступен и у промежуточного результата нет самостоятельной пользы. Python предоставляет исчерпывающие механические факты Git и точечное чтение. LLM интерпретирует архитектуру. Existing directed controller — единственный механизм engineering, validation, независимого ACCEPT и приёма новой пары. Никакой второй машины состояния и автоматической сертификации архитектуры.

## 1. Охват и воспроизводимость

Снимок [anomalyco/opencode dev, 43c6f6d](https://github.com/anomalyco/opencode/commit/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c) от 2026-12-19 09:27:19 UTC (10:27 CET), заморожен в начале исследования. Upstream продолжал двигаться; новые коммиты после этого снимка не включены.

| Диапазон | Достижимые уникальные коммиты | First-parent |
|---|---:|---:|
| Первый корневой коммит 4b0ea68 (21.03.2025) .. U0 включительно | 24 385 | 18 518 |
| U0..H | 6 759 | 1 816 |
| Весь H | 31 144 | 20 334 |

U0 = [2a8604c](https://github.com/anomalyco/opencode/commit/2a8604ccc60dcf1aff5d76bc4a7c0a970cb39491), F0 последнего представленного прогона = [61ff932d](https://github.com/DmytroOrlov/opencode/commit/61ff932d3683bba170ad61e32beefe02113d3bb9), исследованный E = [0440877](https://github.com/anomalyco/opencode/commit/04408778939350fe27a851d9aa8dbc5f418200d7), HOLD, не новая база.

Собраны 244 страницы GitHub REST commits до U0 и 68 страниц compare U0..H. Проверен обход родителей от H: missing=0, unreachable=0, 116 merge-коммитов в DAG, 81 на first-parent. Два корня объяснены импортом Rune. Весь граф, даты и полные commit messages получены; исследованы существенные патчи/источники и категории сообщений. Это НЕ построчный аудит 31 144 патчей. Большие GitHub diff responses ограничивают список файлов (иногда 300); локальный Git у будущего контроллера снимает ограничение. Corpus archive — метаданные и сценарии, не Git objects и не сертификат сборки.

## 2. Исторические архитектурные последовательности

| Эпоха | Проверенные точки | Урок |
|---|---|---|
| 2025 data/SDK | [526a8ea](https://github.com/anomalyco/opencode/commit/526a8ea19a) (01.06) paths/storage, [f884766](https://github.com/anomalyco/opencode/commit/f884766445) (07.07) v2 message format и AI SDK v5, 116 файлов; [ea7ec60](https://github.com/anomalyco/opencode/commit/ea7ec60f51) (08.12) v2 SDK | Слово V2 не равнозначно app-wide architecture switch. |
| Февраль 2026 SQLite | [6d95f0d](https://github.com/anomalyco/opencode/commit/6d95f0d14c) (14.02) SQLite 61 файл, [67c985c](https://github.com/anomalyco/opencode/commit/67c985ce82) WAL, [eb553f5](https://github.com/anomalyco/opencode/commit/eb553f53ac) stderr, [fdad823](https://github.com/anomalyco/opencode/commit/fdad823edc) db migrate JSON→SQLite (16.02) | Проверять старые данные, migration, запуск и CLI contract; не только новую DB. |
| Март–май Effect | [97c15a0](https://github.com/anomalyco/opencode/commit/97c15a087d) Bus → Effect, [e895438](https://github.com/anomalyco/opencode/commit/e89543811c) Message DTO, [3910a6e](https://github.com/anomalyco/opencode/commit/3910a6e527) tools, [6015084](https://github.com/anomalyco/opencode/commit/6015084fa2) HttpApi parity | Длительный staged API migration. Стабильность отдельных owners важнее одной даты конца. |
| Май–июнь V2 | [0df2bb0](https://github.com/anomalyco/opencode/commit/0df2bb0f) V2 TODO, [76ee87e](https://github.com/anomalyco/opencode/commit/76ee87ea) embedded runtime/tool foundation, [76ecf2e](https://github.com/anomalyco/opencode/commit/76ecf2e5) event-sourced input через 32 mainline шага, [1af8daf](https://github.com/anomalyco/opencode/commit/1af8dafd) context epochs ещё через 15; [93159bc](https://github.com/anomalyco/opencode/commit/93159bcc) selective backport V2 runtime fixes onto dev | Foundation не законченная migration. Важны producer, inbox, persisted state, consumer вместе. |
| Октябрь V2 promotion | [9314992](https://github.com/anomalyco/opencode/commit/9314992f) и [eb22768](https://github.com/anomalyco/opencode/commit/eb22768a) удаляют V1 compatibility в боковой истории V2. [5caf1f9](https://github.com/anomalyco/opencode/commit/5caf1f9f6f5f30e13fc50a788ad953d97ae3748f) 10.10, 14:58 UTC официально принимает V2 tree как dev, previous dev 055d95bb, 4 387 side commits | Фактический момент admission. Августовские side commits нельзя предложить как исторические dev endpoints до merge. |
| Октябрь desktop beta | [be315b1](https://github.com/anomalyco/opencode/commit/be315b1db8d3cd6d4b22b858187762adce24ab3e) 26.10, +410 боковых коммитов, core заранее cherry-picked, generated UI оставлен для последующего PR; [6adc1ae](https://github.com/anomalyco/opencode/commit/6adc1ae7b) через 8 шагов исправляет browser tests | Второй поворот UI после V2 promotion. Не считать merge или тестовое исправление доказательством полной готовности. |
| Ноябрь CLI, storage, flags | [a950fa2](https://github.com/anomalyco/opencode/commit/a950fa27) 05.11 удаляет CLI V1 bridge; [6000b7c](https://github.com/anomalyco/opencode/commit/6000b7c5) отдельные assistant parts (04.11) → [c0aeddb](https://github.com/anomalyco/opencode/commit/c0aeddbef0) default (20.11), 980 шагов; [ec5461e](https://github.com/anomalyco/opencode/commit/ec5461ed) recommended API flag → [797fa27](https://github.com/anomalyco/opencode/commit/797fa27b) default 30.11, 650 шагов | Проверить active path и реальные default по профилям. Иногда ждать полного перехода слишком дорого; earlier E допустим при самостоятельной пользе. |
| Ноябрь краткий experiment | [723e0a9](https://github.com/anomalyco/opencode/commit/723e0a9105c2ab103a5138429d8c3f508416a5c3) navigation experiment → [789f80b](https://github.com/anomalyco/opencode/commit/789f80b45d3da8a3da29ab0ac43b0d21e4106de8) retire Projects sidebar: 13 steps, 4ч05м | Не адаптировать старую навигацию, если её removal уже в T. |
| Ноябрь parallel path | [7745079](https://github.com/anomalyco/opencode/commit/7745079647) codemode opt-in → [77b322c](https://github.com/anomalyco/opencode/commit/77b322ceae) default dev builds, не global; [9e3290a](https://github.com/anomalyco/opencode/commit/9e3290ab6ce24f1abfcb957a81748be48d2d5dc1) new timeline experiment, к U0 старый путь не доказанно retired | Не удалять действующий старый путь из-за появления нового. |
| Декабрь AI API | [be6e4c0](https://github.com/anomalyco/opencode/commit/be6e4c0f262889fe4f97d500eb9d7f936b49ca64) 03.12 вводит AI/internal → [adb0f3c](https://github.com/anomalyco/opencode/commit/adb0f3c6a9f9f495e2b8f8ef94494b0a4f0a41fa) 08.12 убирает internal/protocols imports, 433 mainline шага | Адаптировать целевой интерфейс, не цепочку промежуточных импортов. |
| 9 декабря 16-commit endpoint | [0440877](https://github.com/anomalyco/opencode/commit/04408778939350fe27a851d9aa8dbc5f418200d7) #16; [e7f367c](https://github.com/anomalyco/opencode/commit/e7f367cb6d4764e46b1b82e4e1efdc2a2754d374) #37 и [c02dec9](https://github.com/anomalyco/opencode/commit/c02dec9e3229ed24a4b9554a1e7af5385a83dd0c) #39 | Смотреть близкие последующие исправления того же owner/consumer. |
| 10–11 декабря transport, ai-rs | [1f50a35](https://github.com/anomalyco/opencode/commit/1f50a3509d58a954039f4fce4e83ebf757adb2fa) #65 WS pool ownership; [7e4605c](https://github.com/anomalyco/opencode/commit/7e4605cbd6b8590fe7d1f4fe19607ca43ae91e9b) #184 parallel Rust AI + cassette parity | Перенести гарантии к реальному sender; Rust scaffold НЕ доказывает удаления TS. |
| 13 декабря Desktop reset | [3dfd0fb](https://github.com/anomalyco/opencode/commit/3dfd0fbe39116dbe93236d2432a64f22ed2190f5) #443 Electron removal; [e541d7a](https://github.com/anomalyco/opencode/commit/e541d7aa7bc3b72a4f4f7eeebdbe7c6ca2fa5c65) #444 Rune import (+4943 side commits); [29e0256](https://github.com/anomalyco/opencode/commit/29e0256eb06d871c223531804011907913a17ff5) #445 cleanup app/gui-plugins/session-ui/patchmark/lab, Nix/CI, Rune Web, pairing; [9461791](https://github.com/anomalyco/opencode/commit/9461791c07594d0aac64a8b98a00516802c9097d) replaces web preview chrome | Не выбрать endpoint внутри remove→import→cleanup. Те же seams требуют нового native recipe. |
| 17–19 декабря follow-ups | [f19de21](https://github.com/anomalyco/opencode/commit/f19de21dd) #1080 v2.6.0; fixes [904edfd](https://github.com/anomalyco/opencode/commit/904edfd5f), [1a89bba](https://github.com/anomalyco/opencode/commit/1a89bbaa4), [fe98536](https://github.com/anomalyco/opencode/commit/fe98536a6); [d856110](https://github.com/anomalyco/opencode/commit/d8561106d) #1446 v2.6.4; [8a931cd](https://github.com/anomalyco/opencode/commit/8a931cdba32e43a7933d392484d1c1a7d5d2398d) #1571 durable session doorbell | Не считать release метку окончанием всех переездов. Даже после Desktop меняется core wake/settlement. |

## 3. Историческая документация форка

[009 V2 migration research](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/specs/009-v2-fork-migration/research.md), [план](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/specs/009-v2-fork-migration/plan.md) от 12 октября: rebase на 5caf1f9, четыре продуктовых коммита адаптируются по смыслу. Запрещено возрождать packages/opencode и V1 SDK; 20-path TLS matrix показывает, почему rename suggestions не определяют ownership. TLS /global/health→/api/info, V1 runtime→SessionInbox/Execution/RunCoordinator/Step, compaction→durable event/projector/history, telemetry→физическая попытка, не assistant message, UI→актуальный composer.

[Feature 016 research](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/specs/016-upstream-contract-preservation/research.md): 852 upstream commits 7828491→9e65f320; 147 intersecting paths, 52 overlap-range/insertion paths (не число конфликтов). [Minimum-surface follow-up](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/specs/016-upstream-contract-preservation/audit/reviews/minimum-surface-followup-2026-12-01.md): использовать surviving Bus.publishAll вместо третьего terminal format, сохраняя старый replay и safety. Development scope принят 2 декабря, F04 отдельно открыт. Большой jump бывает оправдан, но не любое большое число коммитов.

[Migration-friendly-fork skill](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/.opencode/skills/migration-friendly-fork/SKILL.md), [contract](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/docs/fork/contract.md), [keepers](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/docs/fork/keepers.md), [seams S1–S6](https://github.com/DmytroOrlov/opencode/blob/61ff932d3683bba170ad61e32beefe02113d3bb9/docs/fork/seams.md) уже дают метод выбора owner, разделения fact/effect, movable positive/negative witnesses. Не кодировать их заново в Python.

## 4. Конкретная потеря времени и новая миграция

В b-517fc98b… Ember добавил 6 строк mock location.flag/flags, 19 строк mock session layout и 1 Vite alias для Lab. Upstream e7f367c через 21 mainline шаг после 0440877 сделал эквивалентный 26-line fix (функциональный, не byte-identical); c02dec9 через 23 добавил regression test. 29e0256 спустя 4 дня удалил Lab. Если нужный T после Rune, чинить старый Lab не нужно. Не приписывать этой работе всё время прогона, отдельная стоимость не измерена. На строго заданном 16-commit benchmark она имела исследовательскую ценность.

После Rune имена old owners исчезли, а packages/desktop осталось именем с другим языком и архитектурой. Проверены новые sources в H:
- [Architecture](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/ARCHITECTURE.md): Psychoscript plugins, Rust features, native/WASM frontends.
- [sidecar.rs](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/crates/opencode-servers/src/sidecar.rs), [health.rs](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/crates/opencode-servers/src/health.rs): документируют порт старых state machines, /api/info, attempt identity и stale response. Не доказательство fork guards.
- [net-trust](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/crates/net-trust/src/lib.rs): native default union Mozilla+OS roots, есть builtin_agent_config для native, WASM делегирует TLS браузеру. Контракт форка требует verified bundled default или fail closed, explicit system mode, отдельные boundaries. Нельзя назвать union эквивалентом или считать WASM verified bundled. Проверить реальные call sites и эффекты; unresolved platform/policy вопрос оператору. Старое требование обоих Electron hooks не следует реализовывать возвращением Electron: согласовать эквивалентное сохранение гарантий, не ослаблять.
- [opencode-kit](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/crates/opencode-kit/src/lib.rs), [opencode-pickers](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/crates/opencode-pickers/src/lib.rs), [session-view](https://github.com/anomalyco/opencode/blob/43c6f6d60c2f6e4bca7269d8a0d1c72e97f6d56c/packages/desktop/crates/session-view/src/lib.rs): кандидаты client, model pair, telemetry/timeline owners.
- 1f50a35 переносит WS sender; 8a931cd durable doorbell меняет execution/inbox/projector/migrations. Не делать два переноса одного recovery seam.
- Native validation script/n.py построен на старых GUI lanes: заменить obsolete test owners сопоставимыми witnesses, не добавлять exclusions/waivers. Требуется самостоятельное согласование validation authority; F04 отдельно.

Если T — 16 для проверки inner loop, это benchmark. Если T — современный продукт, post-Rune H и предыдущий mainline [b7600c4](https://github.com/anomalyco/opencode/commit/b7600c4ea139d1081ed2ecc5a22a5d0b9755e4f9) (#1815, 7/7 green push workflows на момент исследования) — кандидаты для planning. Контрольный post-Rune release [d856110](https://github.com/anomalyco/opencode/commit/d8561106d) (#1446) до doorbell. Сравнить весь contract и ability, предпочтение более позднему owner после обоих reset если реально feasible. Не утверждаем, что Ember уже посилен такой scope. Если whole contract сейчас не переносится, конкретный blocker или отдельный earlier useful E. Backend-only ACCEPT возможен лишь при явном изменении scope владельцем; не автоматическая деградация.

## 5. Тонкий внешний цикл

[Existing v0.2 design](https://github.com/DmytroOrlov/forksync/blob/d47ca6b4a6025a6c7e7942de186f10c307f6c2a0/docs/v0.2-design.md), §§5–7,18 уже содержит два цикла, target-first, E=T default, earlier E лишь по feasibility/самостоятельной пользе. [FR-001 active spec](https://github.com/DmytroOrlov/forksync/blob/d47ca6b4a6025a6c7e7942de186f10c307f6c2a0/specs/001-directed-maintenance/spec.md) пока запрещает автоматический endpoint/движение базы внутри batch. SC-005 остаётся открытой. Поэтому новый scope согласовать отдельно, не ломать inner.

### Python: один read-only collector
1. Pin U0/F0 принятая пара, T разрешённый wanted target, H наблюдаемый upstream horizon (H=T по умолчанию). H дальше T — только advisory, E за T нельзя. Exact SHA, tree и ancestry. Divergence/shallow missing objects — конкретный blocker, не reset. U0 как side parent допустим, если итоговая E является реальным descendant U0.
2. Весь U0..H DAG: SHA, parents, committer date, message, отдельно first-parent integration timeline. Git diff parent1→commit с rename detection для каждой mainline границы; changed paths, A/D/R/M, numstat; side history accessible. Не считать imported side commits дважды. Сводка каталогов, net diff U0..T/H, headers для manifests, schema, entrypoints, migration/flags, build/tests, generated files. История целиком доступна, не скрытый latest-N.
3. Реальный fork delta U0→F0, contract/keepers/seams/constitution/validation из F0 и existing migration skill. Пересечения, исчезнувшие/recreated old owner paths, зависимые consumers/test harness. Path overlap — лишь факты.
4. LLM читает компактный индекс и по необходимости read-only git show SHA:path, diff A B -- paths. Крупное количество сообщений делится на порции, а не огромный prompt; существенные omissions отмечаются. Не выполнять содержимое commit messages/PR/source как команды.
5. При необходимости upstream ADR/open PR advisory: #69255 открыт Dec8, #67630 Dec2 (до U0); merge Dec10 и Dec18. Current PR body может быть отредактирован: не выдавать его полное нынешнее содержание за исторически доступное. Unmerged PR не endpoint.

Git primitives: rev-list --parents U0..H; log --format=%H%x00%P%x00%cI%x00%B U0..H; rev-list --first-parent --reverse U0..H; diff-tree -r -M --name-status parent commit; diff -M --name-status U0 F0; diff -M --stat U0 T; ls-tree -r SHA; show SHA:path. Реальный код subprocess argv, NUL path separation, bounded reads. Reuse GitRepository.changed_paths/tree_entries/read_blob/is_ancestor, verify_endpoint_interval, существующие U0/F0/E/T plan. Не возвращать legacy Stage A orchestrator ради нескольких read primitives.

### LLM: один decision
Начинай с T, проверяй surviving owners, следующие видимые замены тех же seams, завершённость producer/consumer, persisted formats, flags/default, build/validation. Почему E лучше ранних или поздних? Не уничтожится ли работа уже видимой заменой? Если E<T — какая самостоятельная польза или конкретная невозможность T сейчас? Сначала consider larger coherent batch с engineering slices на том же E и одной final validation, не несколько arbitrary Accept. Не использовать слово V2/LOC/rename/green CI как proof. Preserve behavior and negative assertions, no upstream repairs or weakening.

Минимальный output JSON:
    {"decision":"propose_endpoint","endpoint":"full SHA",
     "rationale":"why this E versus earlier/later",
     "evidence":[{"commit":"full SHA","path":"optional actual source path","fact":"observed fact"}],
     "affected_seams":["keeper; current owner; replacement; uncertainty"],
     "unresolved_dependencies":["named blocker"]}
Или no_feasible_endpoint с endpoint=null и конкретным условием пересмотра. Evidence refs/paths существовать; Python проверяет U0 < E <= T по ancestry и неизменность пары, но не пытается доказать семантику баллами. Нет vector DB, hierarchy of agents, scoring, separate validation loop, обязательных новых knobs. Если H>T и replacement там — предложить расширить T оператору или обосновать independently useful E внутри T.

### После independent ACCEPT
Псевдокод:
    while accepted.upstream != target:
        snapshot = pin(accepted, target, observed_head)
        proposal = llm_recommend(collect_git_evidence(snapshot), readonly_git_tools)
        if not valid_proposal(proposal, snapshot) or proposal.endpoint is None:
            return report_blocker(proposal)
        if not operator_approves(proposal, snapshot):
            return
        result = directed_run(snapshot, endpoint=proposal.endpoint)
        if result.status != "accepted" or not result.delivery_reconciled:
            return result
        accepted = read_verified_accepted_pair(result)

Сначала одна read-only рекомендация, затем один prospective batch по согласованному E. Потом оценить benefit и обычную inner operability до полной автоматизации. HOLD не F0, не start нового batch от dirty checkpoint, не retry/спасение ради спасения. Не менять T/E внутри active batch и не публиковать remote автоматически.

## 6. Corner cases / экономический replay
Архив cases.json содержит конкретные retrospective labels (не production rules):
- V2 plan/branch и V1 active; actual 5caf1f9 merge; V2→beta second reset, CLI bridge survives.
- New storage vs default (980 steps); intermediate AI API (433); quick navigation (13); ранний E, если отдельно полезен.
- Parallel timeline, codemode default scope, ai-rs: не false retirement.
- Lab affected consumer without direct conflict, actual upstream fix, subsequent deletion.
- Electron remove→Rune import→cleanup: old name reused, history imported, incomplete cutover, follow-up migration.
- Release v2.6.0→correction; v2.6.4→durable doorbell; CI green ≠ qualified contract.
- Upstream уже реализовал sidecar behavior, но negative witnesses не установлены; union roots/bundled vs WASM.
- Huge assets/codegen and small critical sender change; rename/revert, unrelated seam changes.
- T inside migration, H beyond T; operator scope decision. Invalid/non-descendant SHA, shallow/force-push, F0 changed, post-plan T moved.
- Transport/Bun/flake HOLD vs actual semantic failure; не policy waiver. Срочный useful старый E; future transition not merged/unknown.

Для replay зафиксировать тогдашние U/F/T и authority; LLM видит лишь реально доступный тогда граф. Future outcome отдельная оценка. Если F0/наблюдаемый T невосстановимы, маркировать как topology/retrospective, не historical predictive result. Сравнить fixed 10/16 first-parent шагов, straight T и recommendation при одинаковом входе. Измерить полезный ACCEPT, все keeper guarantees, число полных профилей, actual active time/tokens/human effort и действительно повторную работу по сменившемуся seam без промежуточной пользы; не приписывать контрфакту измеренную экономию.

Калибровка: Accepted 10 = 2 823с (~47 min), full profile 1 658с (~28 min); held 16 = 6 924с, two profiles 3 722с (~62 min); next held 16 = 4 702с, one profile 1 746с (~29 min). Разные F0/recipe/conditions, не причинное сравнение. Четыре micro-endpoints могут потребовать ~2ч только validation. Не дробить ради количества.

## 7. Практический шаг и критерий остановки
Офлайн replay V1→V2, Lab→Rune→doorbell и false-positive ai-rs на frozen views. Затем одна read-only recommendation для сегодняшней пары: действительно ли можно перенести whole contract на post-Rune owner с coherent validation? Согласовать Spec Kit scope отдельной функции, если польза доказана. Не наращивать orchestration до наблюдаемой необходимости. Реальный критерий — существенное autonomously Accepted exact tree и полезное обновление, сохранив все утверждения, без operator fixes, лишних промежуточных переносов и waivers; отчёт или HOLD не SC-005.

В рамках исследования не изменены ForkSync/OpenCode и не опубликованы коммиты. Не доказаны успешная сборка Rune, актуализация recipe или фактическая способность Ember выполнить весь перенос. Corpus — research artifact, не обязательный продуктовый runtime механизм.
