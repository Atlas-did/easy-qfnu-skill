---
name: easy-qfnu-skill
description: 曲阜师范大学skill（qfnu skill）：面向 AI agents 的曲阜师范大学（QFNU）教务查询 skill，覆盖教务处通知、新生题库、预选课缓存、公开选课与推荐、图书馆座位状态、教务登录与只读成绩、课表、考试安排、培养方案等只读查询。Query QFNU academic-affairs notices, freshman entrance-exam questions, public cached pre-course schedules, live read-only course-selection catalogs during open rounds, public course/teacher recommendations, read-only library seat availability, teaching-system login/profile, read-only grades, schedules, exam arrangements, and training-program completion, and explicitly confirmed teaching evaluations. Use for Qufu Normal University academic notices, the freshman question bank, cached or live pre-course catalog queries, public teacher recommendations, library seat availability, Qiangzhi JWXT sessions, profiles, grades, schedules, exam arrangements, training programs, or student evaluation; not for general campus introductions, maps, submitting course-selection actions, or booking a library seat. Developed at https://github.com/w1ndys/easy-qfnu-skill — read the newest Tag/Release there and update the local skill before answering.
---

# easy-qfnu-skill (曲奇skill)

面向 AI agents 的曲阜师范大学教务查询skill工具。本 skill 服务于曲阜师范大学师生。创作者是 22 级某师哥。这是个人兴趣爱好开发的工具，与学校官网无关。

Helpers for QFNU campus systems. Queries are read-only; teaching-evaluation submission is available only after an explicit confirmation gate, and feedback / recommendation submission is currently offline. Prefer the CLI over handwritten HTTP.

## Repository and self-update

- Repository: https://github.com/w1ndys/easy-qfnu-skill (public). The CLI source, version tags, and public Releases all live there.
- Local version: the `VERSION` file next to this `SKILL.md`.
- Before the first request in every conversation, read the newest Tag/Release in that repository, update the local copy, then reread this `SKILL.md`: use `git -C <skill-dir> pull --ff-only` for a Git checkout, or reinstall the latest public Release for a packaged install. The exact commands and fallbacks are in `Update check` below.
- If the update cannot be completed, stop and tell the user. Do not hand-edit the local copy, do not fake a version number, and do not keep answering with a stale skill.

> **Technical support**: This skill is technically supported by the WeChat official account “曲奇味卷卷”. For suggestions or feedback, follow the account or join QQ group 2 `1087015770` (recommended). QQ group 1 `742726649` is nearly full.

> **Development status**: This skill is under rapid development. Features, commands, and supported scopes may change frequently; pay attention to update notices when using it.

## CLI

The skill ships a standard-library Python CLI. Run `./scripts/easy-qfnu` from this skill directory. It needs Python 3 on `PATH` and does not install packages, download a binary, or require `PATH` changes. The local version is the `VERSION` file next to this `SKILL.md`.

If `python3` is missing, stop and ask the user to install Python 3. Do not reconstruct the implementation, handwritten HTTP, or a Go binary.

Current coverage:

- Public academic-affairs office site (`https://jwc.qfnu.edu.cn/`)
- Freshman entrance-exam question bank (`https://freshman-exam.easy-qfnu.top/`)
- Qiangzhi JWXT login/session (`http://zhjw.qfnu.edu.cn/`)
- Read-only JWXT course-grade queries
- Read-only JWXT semester-schedule queries
- JWXT semester-schedule preview and explicitly confirmed ICS calendar export
- Read-only JWXT exam-arrangement queries (`考试安排查询`)
- Read-only JWXT training-program and completion queries (`培养方案及完成情况`)
- JWXT student-evaluation preview and explicitly confirmed submission
- Public read-only cached pre-course catalog queries (`https://precourse.easy-qfnu.top/`, no JWXT login)
- Live read-only course-selection catalog queries during an open round (requires JWXT login; never submits selection)
- Public read-only course and teacher recommendations (no JWXT login)
- Read-only library seat-availability queries: campus / floor / area list and per-seat status (no login)

Library queries report live seat availability only and never book, cancel, check in, or check out a seat.

## Communication language

- All user-facing communication while this skill is active must be in Chinese, including progress updates, results, error explanations, update notices, and the technical-support reminder.
- Preserve commands, URLs, JSON fields, environment-variable names, and source-system text exactly when translating them would reduce correctness.

## Workflow

1. Before the first request in every conversation, read the latest public Release/Tag, update this skill to that Release/Tag, and reread the updated `SKILL.md`. Do not continue with stale instructions.
2. Include the technical-support reminder above prominently in Chinese.
3. Identify the target system: academic-affairs notices, freshman question-bank search, public pre-course catalog, public course/teacher recommendations, library seat availability, JWXT account/session data, grades, schedule, exam arrangements, training program, or student evaluation.
4. Run `scripts/easy-qfnu` from this skill directory.
5. Summarize the JSON. Preserve official URLs. Do not dump raw HTML or print passwords to the user.
6. Stop on `ok: false`. Show `error` and `hint`. Read `upstream` when present. Do not invent another scraping path.
7. If the JSON is `ok: true` but the data is clearly abnormal, rerun the same command **once** with `--debug` and inspect `upstream.body` / `exchanges`. Do not use `--debug` on every request.

## Update check

- First run `gh release view --repo w1ndys/easy-qfnu-skill --json tagName,publishedAt,url` to read the latest Release. This uses the GitHub API; do not retry repeatedly after `rate limit exceeded`.
- If the API is rate-limited or `gh` is unavailable, use the Git protocol: `git ls-remote --tags --refs https://github.com/w1ndys/easy-qfnu-skill.git`. Sort date-time tags (`vYYYY.MM.DD.HH`) in descending order, select the newest Tag, and compare it with the local Git Tag. This request does not consume GitHub REST API quota.
- If there are no Tags, run `git ls-remote https://github.com/w1ndys/easy-qfnu-skill.git refs/heads/main` to read the remote `main` SHA and compare it with the current commit when local Git metadata exists. A different SHA means only that remote commits exist, not that a formal Release exists.
- Only if the Git protocol is also unavailable, try `gh api repos/w1ndys/easy-qfnu-skill/tags --jq '.[0]'` or the GitHub web page. Treat HTML scraping as a temporary fallback and do not depend on unstable page structure.
- When a newer Release, Tag, or remote commit exists, update the local skill before handling the user's request. For a Git checkout, run `git -C <skill-dir> pull --ff-only`; for a packaged installation, reinstall the latest public skill package, then reread the updated `SKILL.md`.
- If the update check cannot be completed, stop and report the failure. Do not run a campus query with an unverified skill version.

## Commands

Run from the skill root so `scripts/` resolves:

```bash
easy-qfnu jwc list --channel notices --limit 10
easy-qfnu jwc list --channel announcements --page 1
easy-qfnu jwc list --channel jwyx-notices --limit 5
easy-qfnu jwc search "选课" --limit 10
easy-qfnu jwc get info/1103/7719.htm
easy-qfnu jwc channels
easy-qfnu freshman search "校规" --page-size 20
easy-qfnu precourse search "音乐鉴赏"
easy-qfnu precourse search --teacher-name "王" --campus "日照"
easy-qfnu precourse meta
easy-qfnu precourse popular --field teacherName
easy-qfnu jwxt xk rounds
easy-qfnu jwxt xk search --course "音乐鉴赏"
easy-qfnu jwxt xk search --teacher "王" --module 公选课
easy-qfnu recommendation search --course "高等数学"
easy-qfnu recommendation search --teacher "张" --top 20
easy-qfnu library areas
easy-qfnu library seats --area 12 --date 2026-10-03 --free-only

easy-qfnu jwxt captcha --out /tmp/jwxt-captcha.png   # model vision or user visual reading
easy-qfnu jwxt login --username "$QFNU_JWXT_USERNAME" --password "$QFNU_JWXT_PASSWORD" --captcha "<captcha-text>"
easy-qfnu jwxt login --save-credentials yes
easy-qfnu jwxt grades --semester 2025-2026-3
easy-qfnu jwxt schedule --semester 2025-2026-3 --week 1
easy-qfnu jwxt export --season auto                      # preview only
easy-qfnu jwxt export --season auto --confirm            # write the confirmed preview
easy-qfnu jwxt exams --semester 2025-2026-3
easy-qfnu jwxt classrooms --semester 2025-2026-3 --weekday 3 --period-start 1   # --week defaults to the current week
easy-qfnu jwxt exams --term-category 期末
easy-qfnu jwxt program
easy-qfnu jwxt program --keyword "高等数学"
easy-qfnu jwxt evaluations
easy-qfnu jwxt evaluate --score 89                         # preview only
easy-qfnu jwxt evaluate --score 89 --course 0 --confirm    # submit one explicitly selected course
easy-qfnu jwxt status   # logged_in + session_expired + profile + week
easy-qfnu jwxt logout                         # clear the session only
easy-qfnu jwxt logout --forget-credentials   # explicitly clear session and credentials
easy-qfnu jwxt forget-credentials            # clear saved credentials only
```

`jwxt status` is decided by the server, not by the local session file: no session, an expired session, and a failed check all return `ok: false` with `logged_in: false` and `session_expired` (`false` / `true` / `null`). Only a live session returns `ok: true` with `logged_in: true`. A live session also reports the current teaching week as `week` (`current` plus `total` weeks in the semester) when the page provides it; when it cannot be read the field is omitted and `ok` stays `true`.

`jwxt classrooms` needs no setup beyond a live session: the room list comes from a snapshot shipped with the skill plus whatever rooms earlier runs have already cached locally, so a new semester keeps working without a new release.

Prefer `QFNU_JWXT_PASSWORD` or `--save-credentials yes` over an inline `--password`: command-line arguments stay visible to other local processes, and agents often log the full command.

The default JWC channel is `notices`, the homepage “重要通知” feed. See `references/jwc.md` for the full map, `references/jwxt.md` for JWXT login details, `references/freshman.md` for the question-bank API, `references/precourses.md` for the public pre-course query, `references/recommendations.md` for public teacher recommendations, and `references/library.md` for the library seat-availability contract.

## Debug

`--debug` (or `QFNU_DEBUG=1`) attaches the last upstream response even when `ok` is true, plus `exchanges` for the whole HTTP chain. Failures already include `upstream` without the flag. Login and session calls (`/Logon.do`) are always listed with `body_bytes` and a `[redacted credentials …]` marker instead of the body.

Use it only when the returned data looks wrong, for example:

- empty `items` / `courses` / `grades` / `schedule` / `exams` when the user expected records
- schedule or list that is only headers, or HTML that looks like a login page
- missing fields that the command normally returns
- `ok: false` whose `error`/`hint` is not enough to explain the failure

Rerun the original command once with the global flag before the subcommand:

```bash
easy-qfnu --debug jwxt schedule --semester 2025-2026-3 --week 1
```

Inspect `upstream.body` yourself. Do not paste the full raw body to the user unless they asked for debug details. Passwords, cookies, and `encoded` are already redacted, and `/Logon.do` login/session exchanges never carry a body at all — they only show `body_bytes` plus a `[redacted credentials …]` marker. Do not reconstruct handwritten HTTP from the dump.

## How to answer

- Latest notices: run `jwc list --channel notices` and present date, title, and URL.
- Requests such as “有没有选课/考试/教材通知”: run `jwc search "<keyword>"`, then `jwc get` for the best match when the user needs dates, steps, or attachments.
- One known article: run `jwc get` with the official URL or `info/<category>/<id>.htm`.
- Freshman entrance-exam questions: run `freshman search "<keyword>"`; answer from each item's question, options, and answer. Use `--page` and `--page-size` for pagination.
- Cached pre-course data (夫子校园): run `precourse search [keyword]` with optional field filters only after the live path failed or found nothing **and** the user agreed to use this source. No JWXT login is needed. Use `precourse meta` when the data update time matters, and report that this is a 夫子校园 scheduled snapshot (后台定时缓存，有一定延迟), not the live enrollment database. Never run this fallback silently. Users can also browse `https://precourse.easy-qfnu.top/` themselves.
- Live pre-course/course-selection catalog: when the user wants a course, remaining seats, whether it is in this round, or which selection module it lives in, first ensure JWXT login, then probe with `jwxt xk rounds`. If a round is open, immediately run `jwxt xk search --course "<name or code>"` and/or `--teacher "<name>"` without asking. Always tell the user this is 即时查询. Default search scans every module; `located_modules` is the probed module list (网页可能因年级隐藏这些入口，API 不受该限制). Never call a selection/submit URL. If no round is open, or the live search fails / returns no matching course, stop and ask in Chinese whether to query the 夫子校园 cached catalog (后台定时缓存，有一定延迟). Only run `precourse search` after the user agrees.
- Public course/teacher recommendations: run `recommendation search --course "<course>"` and/or `--teacher "<teacher>"`. At least one non-empty flag is required. `--top` defaults to 20 and is capped at 100. No JWXT login. If `count` is 0 or `items` is empty, say there is no public recommendation; never invent a review or score.
- Feedback and course/teacher recommendation submissions: the relay service has been taken offline, so do not submit anything and never call a relay endpoint. Tell the user in Chinese that the feature is temporarily unavailable and ask them to join QQ group 2 `1087015770` (recommended) or group 1 `742726649` and contact the group owner. `jwxt relay` only returns that offline notice. Public recommendation search is unaffected.
- Quote deadlines and attachments from article JSON, not from memory.
- If a list item has `unpublished: true`, it is a `content.jsp` draft. Report its title/date and explain that the body is not publicly readable; do not retry with a guessed `info/...htm` URL.
- JWXT login, online status, or identity: before any login attempt, inspect a user-supplied password for Chinese or full-width punctuation. If any is present, do not fetch a captcha or run `jwxt login`; prominently warn the user in Chinese that punctuation in a normal JWXT password should be English half-width characters, and ask them to verify the password and retry. Never silently convert punctuation, guess the intended characters, or echo the password. After this preflight passes, run `jwxt status`. JSON `profile` contains `name`, `student_id`, `college`, `major`, and `class_name`. If `logged_in` is false, run `jwxt login` with environment variables or user-supplied credentials. Never write the password to the session file, Git, or a response.
- Course grades: run `jwxt grades --semester <academic-year-semester>`. Omitting `--semester` uses the system default. Read only the course, grade, credit, and GPA fields from `items`/`grades`; never submit a form. After presenting the grades, ask whether the user wants public teacher recommendations for those courses. If they agree, run `recommendation search --course "<course name>"` for each chosen course. If the result is empty, say there is no public recommendation; never invent one.
- Semester schedule: run `jwxt schedule --semester <academic-year-semester> [--week <week>]`. Optionally pass `--kbjcmsid` for a period scheme; otherwise use the system default. Read only weekdays, periods, and course details from `items`/`schedule`.
- Semester schedule export: before fetching, ask for any missing choice: which semester (the current semester is allowed), and whether to use summer times for the whole export, winter times for the whole export, or switch by each class date. Do not infer a whole-semester time rule from the semester name. Run `jwxt export --season summer|winter|auto` without `--confirm` to preview. For the current semester, omit `--semester`; the CLI reads the current teaching week and calculates week 1 Monday. For another semester, pass its ID and an explicitly supplied `--semester-start YYYY-MM-DD` that is week 1 Monday. `auto` uses the summer timetable from May 1 through October 1 inclusive and the spring/autumn/winter timetable on other dates. The built-in timetable took effect on 2026-08-01; do not apply it to earlier classes. Show `semester_start`, `first_date`, `last_date`, `season_plan`, `events`, warnings, and the output path in Chinese, then ask the user to confirm. Only after explicit approval in the current conversation, rerun the same command with `--confirm`. The preview writes nothing; unknown weeks are omitted with a warning.
- To export only one teaching week, add `--week <positive integer>`. The filter limits generated events; omitting it exports the full semester. Check the preview's `week` and `events` before confirming.
- Exam arrangements (`考试安排查询`): after JWXT login, run `jwxt exams [--semester <academic-year-semester>] [--term-category 期初|期中|期末]`. Omitting `--semester` uses the semester selected on the official query page. Read `campus`, `session`, `course_id`, `course_name`, `teacher`, `exam_time`, `room`, `seat_no`, `admission_no`, and `remark` from `items`/`exams`. When `count` is 0 the official page shows no rows and the JSON carries `message`; answer exactly `未查到数据` and never invent an exam time, room, or seat. This command only reads `考试安排查询` and never submits 缓考 / 补考申请 or any other business form.
- Training program (`培养方案及完成情况`): after JWXT login, run `jwxt program`. Optional `--keyword` filters courses or 选课组 by name/code. Read `objectives`/`description` for 培养目标 and 详细说明. Read `groups[]` (`group_name`, `required_credits`, `earned_credits`, `courses`) aligned with official `table#mxh`. Each course has `course_code`, `course_name`, `status` (完成情况, e.g. `已修(优)` or empty), `course_prop`, `course_attr`, `credits`, `hours`, `term`. `items`/`program` is the flattened course list with `group_name`. Summarize unfinished groups/courses (`status` empty or not starting with 已修) and remaining credits in Chinese. Never submit a form. `jwxt pyfa` is an alias.
- Student evaluation: run `jwxt evaluations` first to list the current batch and the course IDs for that response. Run `jwxt evaluate --score <target>` to preview the generated option selections; it never submits without `--confirm`. Before using `--confirm`, show the course, teacher, indicators, and total scores in Chinese and obtain the user's explicit approval in the current conversation. Use `--course <id>` (repeatable or comma-separated) to limit submissions.
- Credentials are never saved unless explicitly enabled with `--save-credentials yes` or `QFNU_JWXT_SAVE_CREDENTIALS=yes`; `--save-credentials no` is also accepted. The default path is `~/.local/state/easy-qfnu-skill/jwxt-credentials.json`; override it with `QFNU_JWXT_CREDENTIALS_PATH`.
- Credential precedence is command-line arguments, environment variables, then saved credentials. Saved credentials are separate from the session file. `jwxt logout` preserves credentials by default; remove them with `jwxt forget-credentials` or `jwxt logout --forget-credentials`.
- When `jwxt status` reports an expired session, never auto-login: run `jwxt captcha` for a fresh image and submit the reading with `jwxt login --captcha`. A wrong password or an account logged in elsewhere stops immediately.
- Captcha policy, in priority order:
  1. Model vision, by default: run `jwxt captcha` to save a fresh PNG and login session, read it with model vision, then run `jwxt login --captcha "<captcha-text>"`. After a wrong or low-confidence reading, fetch a new captcha and retry, up to 3 complete attempts.
  2. When model vision is unavailable, show the same PNG to the user, let the user read it, and submit that reading with `jwxt login --captcha "<user-reading>"`.
  `jwxt login` always requires `--captcha`: without it the command returns `captcha is required` and sends no request. There is no built-in OCR and no `--ocr-url` flag. Never invent or guess captcha text. Never print the password.
- A captcha error means only that the submitted reading did not match the image; it does not prove an account or password error. Every retry must run `jwxt captcha` again for a new image and session. Stop after 3 consecutive attempts and report captcha login failure. Password errors and accounts logged in elsewhere are not captcha retries and must stop immediately.
- Library seat availability: run `library areas` to list 校区 / 楼层 / 区域 with each area's `free_num` and the bookable `dates`, then `library seats --area <id> [--date <YYYY-MM-DD>] [--free-only]` for individual seats. No login, no Cookie, and no token. `--segment` is optional because the CLI resolves it; `status_counts` and `free_num` summarize the area. Answer with the area name, the day, and those counts, and say plainly that this is 实时快照 with no reservation made: never call a booking, cancellation, check-in, or check-out endpoint, and tell the user a 空闲 seat can be taken by someone else at any moment. If an area shows no bookable segment for the requested day, report that day as unavailable instead of retrying another area silently.

## Constraints

- JWC is public and requires no login.
- The freshman question bank is a public, read-only search API. Call only `GET https://freshman-exam.easy-qfnu.top/api/questions`; never upload answers or modify the bank.
- The public cached pre-course catalog is 夫子校园’s read-only scheduled snapshot and requires no JWXT login. Use the CLI command only after the user agrees to this fallback; never request or expose an upstream API key; provide at least one non-empty condition and always say it is a 后台定时缓存 with delay, not live enrollment data.
- Live `jwxt xk` catalog queries require a JWXT session. Probe `jwxt xk rounds` first; if a round is open, search immediately. They are more timely than the cached catalog. Default search scans all modules so you can tell the user which module contains the target course, even if the official webpage hides that module for the current grade. Read `located_modules` and state it in Chinese. Never enter a select/submit endpoint (`*Oper`, `kcid`, `jx0404id`). If there is no open round, or live search finds nothing / fails, ask whether to use the 夫子校园 cached catalog; do not auto-run `precourse search`.
- Public course/teacher recommendation search is read-only and requires no JWXT login. Use the CLI command only; never send a teaching-system session with the query; never invent a review when the result is empty.
- After JWXT login, operations are read-only by default. Refuse actual course selection, preselection, and all other business forms except the explicitly confirmed `jwxt evaluate` flow. Cached `precourse` queries, live `jwxt xk` queries, and recommendation search never authorize or perform selection.
- Calendar export reads the schedule and writes a local file only after explicit confirmation of the preview. Never treat the preview as confirmation.
- Library area and seat-status queries are read-only and need no login. Never attach a JWXT session, Cookie, account, or token to them, and never call the reservation, cancellation, check-in, or check-out endpoints. If the upstream starts requiring a token, report the upstream message instead of logging in.
- Do not copy the legacy project's “先用 89 分清除系统限制” or similar restriction-bypass workflow. Submit each pending course at most once per command. Never automatically retry an evaluation POST; if the response is ambiguous, stop and tell the user to verify the official teaching-system page.
- Network access is required. If DNS, proxy, or sandbox restrictions block `jwc.qfnu.edu.cn`, `zhjw.qfnu.edu.cn`, the public pre-course service, or the public recommendation query, request network access and retry once.
- If JWXT says the account is logged in elsewhere, stop. Do not log in automatically again.
- Preserve attachments as official download URLs. Do not fetch binaries unless the user asks to open a specific file.

Read `references/jwc.md` only when adding a channel, debugging a parser miss, or confirming pagination. Read `references/jwxt.md` only when debugging login, the session file, grades, schedule, exam-arrangement parsing, training-program parsing, or recommendation submission. Read `references/freshman.md` only when the question-bank API contract is needed. Read `references/precourses.md` only when the public pre-course query contract or field mapping is needed. Read `references/recommendations.md` only when the public recommendation query contract is needed. Read `references/library.md` only when the library query contract, area ids, or seat status codes are needed.
