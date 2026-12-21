# QFNU Qiangzhi teaching system

Base: `http://zhjw.qfnu.edu.cn/`

Product: Qiangzhi (`强智`) `jsxsd`

Current coverage: login, session, student profile, course grades, semester schedule and confirmed ICS export, training-program completion, live read-only course-selection catalog search during an open round, explicitly confirmed student evaluations, and explicitly confirmed course/teacher recommendation submission. Queries are read-only; do not reconstruct the captcha or encryption flow in the agent; call `scripts/easy-qfnu jwxt`. Never submit a course-selection action.

## Authentication

Before fetching a captcha or attempting login, inspect a user-supplied password for Chinese or full-width punctuation. If any is present, stop and prominently warn the user in Chinese: punctuation in a normal JWXT password should be English half-width characters; verify the password and retry. Never silently convert punctuation, guess the intended characters, or echo the password.

Login uses 5 sequential steps on **one Cookie jar**:

1. `GET /` — plant session cookies
2. `GET /verifycode.servlet` — download captcha image bytes
3. `POST /Logon.do?method=logon&flag=sess` — empty body → `scode#sxh`
4. `POST /Logon.do?method=logonLdap` — `userAccount=&userPassword=&RANDOMCODE=<captcha>&encoded=<encoded>`; the CLI follows the returned same-origin SSO redirect chain to establish the JSXSD session, but never follows an external-origin redirect.
5. `GET /jsxsd/framework/xsMain.jsp` — **do not follow redirects**; success is HTTP 200 plus `教学一体化服务平台` or `glyphicon-class`

Password errors stop immediately. Captcha errors restart from step 1, for at most 3 rounds. This applies to every captcha attempt, including the agent repeating the manual `captcha` + `login --captcha` pair. Retry network 5xx, 429, and timeout failures up to 3 times with a 1-second delay. If the site says the account is logged in elsewhere, stop; automatic status recovery never retries that case.

`encoded` is `username + "%%%" + password` with `scode` characters inserted using `sxh` digit counts on the first 20 plaintext characters. The encoding is implemented inside the Python CLI.

**Credential responses are never echoed to callers.** The failed-login page from `/Logon.do?method=logonLdap` re-renders the login form with the submitted plaintext password filled into `id="userPassword"` (verified against the live site with a synthetic account on 2026-10-02). Exchanges under `/Logon.do` are therefore recorded with `body_bytes` plus `[redacted credentials response, N bytes]` / `[redacted credentials request, N bytes]`, in `--debug` mode too. Other pages keep HTML-attribute redaction (`value="[redacted]"` on credential fields).

### Captcha: model vision, else the user

There is no OCR service in this path:

1. Run `easy-qfnu jwxt captcha --out <png>`. It resets the jar, plants session cookies, downloads the image, writes `<png>`, and persists the jar with `captcha_pending: true`.
2. Read the PNG with model vision. When model vision is unavailable, show the same file to the user and use the user's reading.
3. Run `easy-qfnu jwxt login --username <student-id> --password <password> --captcha <captcha-text>`. It reuses the saved jar, fetches `scode#sxh`, builds `encoded`, and submits. A wrong captcha means only that this reading failed. Fetch a new image and retry, up to 3 complete captcha sessions before reporting failure.

`jwxt login` without `--captcha` fails with `captcha is required` and sends no request. There is no built-in OCR and no `--ocr-url` flag or `QFNU_OCR_URL` variable.

## Session and credentials

Cookies are written to `~/.local/state/easy-qfnu-skill/jwxt-session.json`; override the path with `QFNU_JWXT_COOKIE_PATH`. The file mode is `0600`. Never store the password there or commit the file.

Credentials come from `--username`/`--password`, `QFNU_JWXT_USERNAME`/`QFNU_JWXT_PASSWORD`, or saved credentials. Never echo the password into chat logs. Prefer the environment variable or saved credentials over `--password`: argv stays visible in local process listings.

Credentials are never saved unless explicitly enabled with `--save-credentials yes` or `QFNU_JWXT_SAVE_CREDENTIALS=yes`; `--save-credentials no` is also accepted. Saved credentials are stored at `~/.local/state/easy-qfnu-skill/jwxt-credentials.json`; override the path with `QFNU_JWXT_CREDENTIALS_PATH`. Its parent directory uses mode `0700` and the file uses `0600`.

Credential precedence is command-line arguments, environment variables, then saved credentials. `jwxt status` never logs in automatically: an expired session returns a manual captcha hint. Wrong passwords and accounts logged in elsewhere stop without any automatic attempt.

`jwxt status` never trusts the local session file: it loads the cookies, calls `xsMain.jsp`, and treats a non-200 response, `请输入账号` / `请输入密码` / `请输入验证码` in the body, or a missing success marker as expired. No session (`session_expired: false`), an expired session (`session_expired: true`), and a failed check (`session_expired: null`) all return `ok: false` with `logged_in: false` plus a `hint`; only a healthy session returns `ok: true` with `logged_in: true`. A caller that reads only `ok` can no longer mistake a dead session for a live one.

A healthy `jwxt status` also reports the current teaching week as `week: {"current": 3, "total": 16}` when the personal-center page carries it (`current` is the current week, `total` the number of weeks in the semester). When the week cannot be read, `week` is omitted and every other field, including `ok: true`, stays as before.

## CLI

```bash
easy-qfnu jwxt captcha --out <png>             # model vision or user visual reading
easy-qfnu jwxt login --username <student-id> --password <password> --captcha <captcha-text>
easy-qfnu jwxt login --save-credentials yes
easy-qfnu jwxt grades --semester 2025-2026-3
easy-qfnu jwxt schedule --semester 2025-2026-3 --week 1
easy-qfnu jwxt export --season auto                        # preview only
easy-qfnu jwxt export --season auto --confirm              # write after explicit approval
easy-qfnu jwxt classrooms --semester 2025-2026-3 --week 3 --weekday 3 --period-start 1  # --week optional
easy-qfnu jwxt program
easy-qfnu jwxt program --keyword "高等数学"
easy-qfnu jwxt evaluations
easy-qfnu jwxt evaluate --score 89                         # preview only
easy-qfnu jwxt evaluate --score 89 --course 0 --confirm    # submit after explicit approval
easy-qfnu jwxt status
easy-qfnu jwxt logout                         # clear the session; preserve credentials
easy-qfnu jwxt logout --forget-credentials   # explicitly clear session and credentials
easy-qfnu jwxt forget-credentials            # clear saved credentials only
easy-qfnu jwxt xk rounds                     # list open selection rounds
easy-qfnu jwxt xk search --course "音乐鉴赏"  # live catalog; probes every module by default
```

JSON always includes `ok` and `source: "jwxt"`. Failures contain `ok: false`, `error`, and optionally `hint`.

`jwxt classrooms` looks up rooms with no class in a chosen period. `--week` may be omitted: the CLI then uses the current teaching week. When the current week cannot be determined the command fails and asks for an explicit `--week` instead of querying classrooms.

The room list is kept locally rather than fetched each run: the skill ships a snapshot of classroom names, and every semester timetable it reads adds that semester's rooms to a local cache (its directory is `QFNU_CLASSROOM_CACHE_PATH`, default `~/.local/state/easy-qfnu-skill/classroom-schedule/`). A new semester therefore works without a new release. Rooms known only from timetables have an empty `jsid`; `excluded_year_round_idle_count` counts rooms known locally that this academic year's timetables never mention.

`jwxt xk rounds` lists open selection rounds. `jwxt xk search` is the live catalog: it enters the round, scans selection modules (default: all five), and returns remaining seats, teachers, times, and `located_modules` (which module actually contains the course). Tell the user this is 即时查询, more accurate than the 夫子校园 cached catalog, and that the official webpage may hide modules by grade while this query does not. If several rounds are open, pass `--round`. Probe rounds first and search immediately when a round is open. If none are open, or live search fails / finds no matching course, stop and ask whether to query the 夫子校园 cached catalog (`precourse search`; 后台定时缓存，有一定延迟). Never auto-run that fallback. Never reconstruct a select/submit request.

`jwxt status` and successful `jwxt login` also return `profile`:

| Field | Source |
|---|---|
| `name` | `xsMain_new` label `学生姓名`; fallback to the `glyphicon-class` header in `xsMain.jsp`, excluding `消息通知` and `退出` |
| `student_id` | `学生编号` |
| `college` | `所属院系` |
| `major` | `专业名称` |
| `class_name` | `班级名称` |
| `photo_url` | `/jsxsd/grxx/xszpLoad`, when a photo exists |

Do not fetch the photo binary unless the user asks. Session JSON may cache `name`, `student_id`, `college`, `major`, and `class_name`, but never the password.

## Student evaluation

The evaluation flow follows the confirmed Qiangzhi endpoints from the legacy `easy-qfnu-xspj` project, adapted to the current shared Cookie session:

| Purpose | URL | Method |
|---|---|---|
| Find active evaluation batch (`学生评价`) | `/jsxsd/xspj/xspj_find.do` | GET |
| List course/teacher entries | `/jsxsd/xspj/xspj_list.do?...` | GET, then POST for later pages |
| Read one evaluation form | `/jsxsd/xspj/xspj_edit.do?...` | GET |
| Submit selected indicators | `/jsxsd/xspj/xspj_save.do` | POST, only with `--confirm` |

Run `jwxt evaluations` before `jwxt evaluate`. The latter fetches each pending course, parses hidden form parameters and radio options, and returns a JSON preview with the course ID from that response, course, teacher, indicator selections, and total score. It performs no POST unless `--confirm` is present. The default target is 89; pass `--score` for another target from 0 to 100. Pass `--course` repeatedly or with comma-separated IDs from the list output.

The agent must display the preview in Chinese and obtain explicit approval in the current conversation before adding `--confirm`. The CLI skips entries already marked `已评` or `已提交`. A target of 100 may trigger the system's option restriction; 98 or lower is recommended. It submits each course at most once and stops after the first ambiguous or failed POST so the user can verify the official page. It does not submit free-text comments and does not use the legacy project's “先用 89 分清除系统限制” restriction-bypass behavior.

## Profile pages

| Method | URL | Description |
|---|---|---|
| GET | `/jsxsd/framework/xsMain.jsp` | Successful-login page and sidebar. The header name is in `span.glyphicon-class`. |
| GET | `/jsxsd/framework/xsMain_new.jsp?t1=1` | Personal-center card; primary data source for `status`. |
| GET | `/jsxsd/grxx/xszpLoad` | Student photo binary. |
| GET | `/jsxsd/grsz/grsz_xggrxx.do` | `修改个人信息` form with account, name, and security fields. It has a `保存` button; **never POST it**. |
| GET | `/jsxsd/xsxj/xjxxgl.do` | `学籍信息管理` is a modification-request list, not a student profile card. |

These guessed paths returned `非法访问`: `/jsxsd/grxx/xsxx`, `/jsxsd/grxx/xsxx.do`, `/jsxsd/xsxj/xsxx.do`, `/jsxsd/xsxj/xsxjxx.do`, `/jsxsd/xsxj/toXsxx.do`.

## Probed read-only endpoints

All paths are under `http://zhjw.qfnu.edu.cn`. Reuse the login Cookie jar. The CLI follows same-origin redirects only during the login handoff; keep redirects manual on authentication-sensitive query/profile pages. If the body contains `请输入账号`, `请输入密码`, and `请输入验证码`, the session is expired.

### Confirmed HTTP 200 while logged in

| Purpose | URL | Notes |
|---|---|---|
| Course-grade query shell (`课程成绩查询`) | `/jsxsd/kscj/cjcx_frm` | iframe containing `cjcx_query` and `cjcx_list?kksj=<semester>` |
| Grade list (`成绩列表`) | `/jsxsd/kscj/cjcx_list` | HTML table with semester, course ID/name, group, grade and flag, credits, hours, GPA, retake semester, assessment method/type, and course attributes. Parameter `kksj`, e.g. `2025-2026-3`. CLI: `jwxt grades --semester <semester>`. |
| Standardized-exam grades (`等级考试成绩`) | `/jsxsd/kscj/djkscj_list` | GET 200 |
| Semester schedule (`学期理论课表`) | `/jsxsd/xskb/xskb_list.do` | Read-only GET. Parameters: `xnxq01id` (semester), `zc` (week; empty means all), `sfFD=1`, optional `kbjcmsid` (period scheme). Cells are in `#kbtable` / `.kbcontent`. CLI: `jwxt schedule --semester <semester> [--week <week>]`. |
| Today's homepage schedule fragment (`首页当日课表`) | `/jsxsd/framework/main_index_loadkb.jsp?rq=YYYY-MM-DD` | Loaded by `xsMain_new` using jQuery `.load`; optional `sjmsValue`. |
| Exam arrangements (`考试安排查询`) | `/jsxsd/xsks/xsksap_query` | GET 200. Query shell only; the list comes from POST `/jsxsd/xsks/xsksap_list`. CLI: `jwxt exams`. |
| Course-selection center (`学生选课中心`) | `/jsxsd/xsxk/xklc_list` | CLI `jwxt xk rounds` lists open rounds. `jwxt xk search` enters a round only to query course JSON; never call `*Oper` selection URLs. |
| Course-selection results (`选课结果查询`) | `/jsxsd/xkgl/xsxkjgcx` | GET 200 |
| Academic calendar (`教学周历`) | `/jsxsd/jxzl/jxzl_query` | GET 200 |
| Program plan and completion (`培养方案及完成情况`) | `/jsxsd/pyfa/topyfamx` | GET 200; large page. CLI: `jwxt program` (alias `jwxt pyfa`). Parser matches easy-qfnu-web: `span#pymb` (培养目标 / 详细说明) and `table#mxh` rows. A cell containing both `应修` and `已修` starts a 选课组; later rows in the group have no group cell. Skip 表头 / 小计 / 合计. Optional `--keyword` filters groups or courses. Never submit a form. |

Complete grade-query iframe paths:

```text
GET /jsxsd/kscj/cjcx_query          # query controls
GET /jsxsd/kscj/cjcx_list?kksj=2025-2026-3
```

Read-only schedule query, equivalent to selecting a semester in the UI:

```text
GET /jsxsd/xskb/xskb_list.do?xnxq01id=2025-2026-3&zc=&sfFD=1&kbjcmsid=94786EE0ABE2D3B2E0531E64A8C09931
```

Use the page's currently selected `kbjcmsid`; never hard-code it.

`jwxt schedule` returns identical `items` and `schedule` arrays. Every non-empty cell contains `day`, the raw `period` text, `course_name` from the first line, detail `lines`, and joined `text`. Skip unknown weekday columns instead of guessing dates.

`jwxt export` converts the parsed schedule into an ICS calendar without changing anything in JWXT. It defaults to preview mode and writes `--out` only when the same command is repeated with `--confirm`. The preview reports `semester_start`, the event `first_date` and `last_date`, `season_plan`, `events`, `course_blocks`, any `warnings`, and the destination `path`; `dry_run: true` and `requires_confirmation: true` mark it as unwritten. After writing, both are `false`.

`--season auto` chooses the timetable for each class date: May 1 through October 1 inclusive uses the summer timetable; other dates use spring/autumn/winter. `summer` or `winter` deliberately overrides every event in that export. The built-in timetable took effect on 2026-08-01; exporting an event before that date fails instead of silently applying the new times. The first period starts at `08:05` after the five-minute current-affairs segment.

Omitting `--semester` exports the current semester. Unless `--semester-start` is supplied, the CLI reads the current teaching week, calculates week 1 Monday, and returns the result in the preview for approval. Supplying `--semester` requires an explicit `--semester-start` that parses as a Monday. Invalid or unresolvable dates fail before the schedule request or file write.

`--week` accepts one positive integer and limits both preview and confirmed ICS to that teaching week. The export filters each course's `weeks` locally, so a full week range returned by JWXT cannot expand beyond the requested week. Invalid values fail before the schedule request or file write. Omit `--week` to export all weeks.

Read-only exam-arrangement query, equivalent to `考试安排查询`: GET the shell to read the default semester, then POST the form the page submits (`ksapQueryForm.action = /jsxsd/xsks/xsksap_list`, `target=fcenter`).

```text
GET  /jsxsd/xsks/xsksap_query
POST /jsxsd/xsks/xsksap_list
     xqlbmc=<期初|期中|期末|空> dqxnxq= ckbz= sxxnxq= xnxqid=<semester> xqlb=<1|2|3|空>
```

`#xnxqid` lists all semesters with the current one `selected`; `jwxt exams` reuses that selection when `--semester` is omitted, so no semester is hard-coded. `sxxnxq`, `dqxnxq`, and `ckbz` are empty in the served HTML and stay empty, exactly like the browser submission. The response holds `table#dataList`: header `序号 校区 考试场次 课程编号 课程名称 授课教师 考试时间 考场 座位号 准考证号 备注 操作`, and one row per exam. Map by header text, ignore `序号` and `操作`, and drop cells that are empty. When the student has no arrangements the table has a single `<td colspan="10">未查询到数据</td>` row; the CLI then returns `count: 0`, empty `items`/`exams`, and `message: 未查到数据` so the agent can answer directly instead of showing an empty table. Never POST 缓考 / 补考申请 (`ksap_bz.do`, application URLs) or any other form on this page.

If the response is neither the `dataList` table nor a login page — for example a maintenance page or a changed layout — `jwxt exams` fails with `exam list page is not recognised` instead of reporting `未查到数据`, so a structural change cannot be mistaken for "no arrangements".

### Sidebar menu from `xsMain.jsp`

The source menu groups are: `教学评价` / `我的申请` / `我的考试` / `成绩管理` / `培养方案` / `我的课表` / `选课管理` / `教材管理` / `辅修管理` / `实验教学` / `创新学分` / `毕业设计` / `学科竞赛` / `公告留言` / `个人信息` / `在线问答` / `教学周历` / `学籍管理` / `我的成绩` / `毕业管理` / `优秀生转专业`.

Useful read-only `data-url` values, all prefixed with `/jsxsd`:

| Menu item | `data-url` |
|---|---|
| Semester schedule (`学期理论课表`) | `/xskb/xskb_list.do` |
| Lab schedule (`实验课表查询`) | `/syjx/toXskb.do` |
| Cohort/teacher/classroom/course schedules (`班级/教师/教室/课程课表`) | `/kbcx/kbxx_xzb` `/kbcx/kbxx_teacher` `/kbcx/kbxx_classroom` `/kbcx/kbxx_kc` |
| Course grades (`课程成绩查询`) | `/kscj/cjcx_frm` |
| Standardized-exam grades (`等级考试成绩`) | `/kscj/djkscj_list` |
| Exam arrangements (`考试安排查询`) | `/xsks/xsksap_query` |
| Course-selection results (`选课结果查询`) | `/xkgl/xsxkjgcx` |
| Student-status management (`学籍信息管理`) | `/xsxj/xjxxgl.do` |
| Academic warning (`学业预警查询`) | `/xsxj/xsyjxx.do` |
| Program plan and completion (`培养方案及完成情况`) | `/pyfa/topyfamx` |
| Academic calendar (`教学周历查看`) | `/jxzl/jxzl_query` |

Never submit write or application workflows exposed by the menu except the dedicated, explicitly confirmed `jwxt evaluate` flow: deferred-exam requests, make-up exam registration, actual course selection (`*Oper` / `kcid` / `jx0404id`), preselection or any other enrollment action, textbook confirmation, minor enrollment/withdrawal, lab reservation, innovation-credit application, thesis uploads, major-change requests, personal-information saves, or student-status edits (`toEditxsxx.do`). `jwxt xk` may enter an open round only to search the catalog JSON; it does not authorize selection. Cached `precourse` queries and `recommendation search` are also read-only.

## Feedback and recommendation submission (offline)

Feedback and course/teacher recommendation submissions went through the cloud relay at `hub.easy-qfnu.top`. That service and its Vercel project were deleted, so no submission path exists anymore. `jwxt relay` is an offline stub that returns `ok: false`, `error: "反馈与推荐提交暂时不可用"`, and a hint pointing at QQ group 2 `1087015770` (recommended) or group 1 `742726649`.

Tell the user the feature is temporarily unavailable and ask them to contact the group owner. Do not POST to a relay endpoint, do not keep a dead endpoint in the code, and do not rebuild the removed relay client.

Querying public recommendations does not use JWXT; run `recommendation search` as documented in `references/recommendations.md`. After a successful `jwxt grades` response, ask whether the user wants those public teacher recommendations; if they agree, search by course name and never invent a result.

## Out of scope

Course selection, preselection, personal-information saves, and every business-form submission other than the explicitly confirmed `jwxt evaluate` command are prohibited. The public `precourse` catalog, `recommendation search`, and `library` queries are separate read-only commands that need no JWXT session. Grade and schedule queries remain read-only CLI operations.
