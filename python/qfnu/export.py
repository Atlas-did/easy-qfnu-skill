"""把教务课表导出为 ICS 日历文件。

只读：复用 jwxt schedule 的解析结果，不碰任何选课或表单提交。

为什么逐周展开而不是用 RRULE：
教务的周次经常是断续的（1-8 周、1-16 周，还可能跨假期），且不同节次的课
周次不同。逐周生成独立 VEVENT 不需要日历端理解"教学周"，导入后所见即所得，
也避免 RRULE 在调休、停课时的错位。
"""

import datetime
import hashlib
import json

from .jwxt_auth import WEEK_MANUAL_HINT, fetch_teaching_week
from .jwxt_schedule import schedule as fetch_schedule
from .timeslots import SCHEDULE_EFFECTIVE_DATE, season_for_date, span_for_sections
from .result import failure, success

WEEKDAY_INDEX = {
    "周一": 1,
    "周二": 2,
    "周三": 3,
    "周四": 4,
    "周五": 5,
    "周六": 6,
    "周日": 7,
}


class UnsupportedScheduleDate(ValueError):
    """课表日期早于当前作息表的生效日期。"""


def campus_today():
    return datetime.datetime.now(datetime.timezone(datetime.timedelta(hours=8))).date()


def resolve_semester_start(client, semester, explicit):
    hint = "请用 --semester-start YYYY-MM-DD 指定该学期第一周的周一"
    if explicit:
        try:
            start = datetime.date.fromisoformat(explicit)
        except ValueError:
            return None, failure("jwxt", "学期起始日期无效", hint)
        if start.weekday() != 0 or start.isoformat() != explicit:
            return None, failure("jwxt", "学期起始日期必须是 YYYY-MM-DD 格式的周一", hint)
        return explicit, None
    if semester:
        return None, failure("jwxt", "指定学期时不能直接套用当前教学周", hint)
    info, error = fetch_teaching_week(client)
    if error:
        if error.get("hint") == WEEK_MANUAL_HINT:
            error = dict(error, hint=hint)
        return None, error
    today = campus_today()
    days = today.weekday() + 7 * (info["current"] - 1)
    return (today - datetime.timedelta(days=days)).isoformat(), None


def resolve_export_week(week):
    """导出只接受正整周次；空值表示导出所有周。"""
    value = (week or "").strip()
    if not value:
        return None, None
    if not value.isascii() or not value.isdigit() or int(value) < 1:
        return None, failure("jwxt", "导出周次必须是正整数", "请用 --week 指定单个周次，例如 --week 3")
    return int(value), None


def escape_text(value):
    """ICS 文本转义。"""
    text = str(value if value is not None else "")
    text = text.replace("\\", "\\\\")
    text = text.replace(";", "\\;")
    text = text.replace(",", "\\,")
    text = text.replace("\r\n", "\\n").replace("\n", "\\n")
    return text


def fold_line(line):
    """按 RFC 5545 折行：单行不超过 75 字节，续行以空格开头。"""
    if len(line.encode("utf-8")) <= 75:
        return line
    pieces = []
    current = b""
    for char in line:
        encoded = char.encode("utf-8")
        if len(current) + len(encoded) > 74:
            pieces.append(current.decode("utf-8"))
            current = b" " + encoded
        else:
            current += encoded
    if current:
        pieces.append(current.decode("utf-8"))
    return "\r\n".join(pieces)


def date_add_days(iso_date, days):
    """在 ISO 日期上加减天数。"""
    base = datetime.date.fromisoformat(iso_date)
    return (base + datetime.timedelta(days=days)).isoformat()


def dedupe_items(items):
    """去掉课表网格重复给出的同一课程块。

    教务把跨大节的课在多个网格行重复列出（例如 [06-07-08节] 同时落在
    "第6~7节"与"第8~9节"两行），不去重会在日历里出现重复事件。
    """
    seen = set()
    result = []
    for item in items:
        key = (
            item.get("course_name", ""),
            item.get("day", ""),
            tuple(item.get("sections") or []),
            tuple(item.get("weeks") or []),
            item.get("room", ""),
            item.get("teacher", ""),
        )
        if key in seen:
            continue
        seen.add(key)
        result.append(item)
    return result


def filter_items_by_week(items, week):
    """把课表条目限制到指定周，避免依赖上游返回的周次范围过滤。"""
    if week is None:
        return items
    selected = []
    for item in items:
        weeks = item.get("weeks") or []
        if weeks and week not in weeks:
            continue
        selected.append(dict(item, weeks=[week] if week in weeks else []))
    return selected


def build_events(items, semester_start, season="auto"):
    """课表条目 -> 事件列表（已按周展开并排序）。"""
    events = []
    seen = set()
    for item in dedupe_items(items):
        weekday = WEEKDAY_INDEX.get(item.get("day", ""))
        if not weekday:
            continue
        sections = item.get("sections") or []
        for week in item.get("weeks") or []:
            day = date_add_days(semester_start, (week - 1) * 7 + (weekday - 1))
            if day < SCHEDULE_EFFECTIVE_DATE:
                raise UnsupportedScheduleDate(day)
            actual_season = season_for_date(day) if season == "auto" else season
            span = span_for_sections(sections, actual_season)
            if span is None:
                continue
            start_clock, end_clock = span
            compact = day.replace("-", "")
            identity = (day, sections, item.get("course_name", ""), item.get("room", ""), item.get("teacher", ""))
            uid = hashlib.sha256(json.dumps(identity).encode("utf-8")).hexdigest() + "@easy-qfnu"
            if uid in seen:
                continue
            seen.add(uid)
            start = compact + "T" + start_clock.replace(":", "") + "00"
            end = compact + "T" + end_clock.replace(":", "") + "00"
            parts = []
            if item.get("teacher"):
                parts.append("教师：" + item["teacher"])
            parts.append("第 " + str(week) + " 周")
            if sections:
                parts.append("第 " + ",".join(str(value) for value in sections) + " 节")
            events.append(
                {
                    "uid": uid,
                    "start": start,
                    "end": end,
                    "summary": item.get("course_name", ""),
                    "location": item.get("room", ""),
                    "description": " ".join(parts),
                    "week": week,
                    "season": actual_season,
                }
            )
    events.sort(key=lambda event: event["start"])
    return events


def season_plan(events):
    """汇总实际用于事件作息的季节、数量和日期范围。"""
    plan = []
    for season in ("summer", "winter"):
        dates = [event["start"][:8] for event in events if event["season"] == season]
        if not dates:
            continue
        plan.append(
            {
                "season": season,
                "events": len(dates),
                "first_date": dates[0][:4] + "-" + dates[0][4:6] + "-" + dates[0][6:],
                "last_date": max(dates)[:4] + "-" + max(dates)[4:6] + "-" + max(dates)[6:],
            }
        )
    plan.sort(key=lambda item: item["first_date"])
    return plan


def render_ics(events, calendar_name="QFNU 课表"):
    """事件列表 -> ICS 文本。"""
    lines = [
        "BEGIN:VCALENDAR",
        "VERSION:2.0",
        "PRODID:-//easy-qfnu-skill//QFNU Schedule//CN",
        "CALSCALE:GREGORIAN",
        "METHOD:PUBLISH",
        "X-WR-CALNAME:" + escape_text(calendar_name),
        "X-WR-TIMEZONE:Asia/Shanghai",
    ]
    stamp = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
    for event in events:
        lines.extend(
            [
                "BEGIN:VEVENT",
                "UID:" + event["uid"],
                "DTSTAMP:" + stamp,
                "DTSTART;TZID=Asia/Shanghai:" + event["start"],
                "DTEND;TZID=Asia/Shanghai:" + event["end"],
                "SUMMARY:" + escape_text(event["summary"]),
                "LOCATION:" + escape_text(event["location"]),
                "DESCRIPTION:" + escape_text(event["description"]),
                "END:VEVENT",
            ]
        )
    lines.append("END:VCALENDAR")
    return "\r\n".join(fold_line(line) for line in lines) + "\r\n"


def export_ics(client, semester, week, mode, output, semester_start, season, name, confirm=False):
    """预览课表导出；只有明确确认后才写出 ICS 文件。"""
    selected_week, error = resolve_export_week(week)
    if error:
        return error
    week = "" if selected_week is None else str(selected_week)
    semester_start, error = resolve_semester_start(client, semester, semester_start)
    if error:
        return error
    result = fetch_schedule(client, semester, week, mode)
    if not result.get("ok"):
        return result
    items = filter_items_by_week(result.get("items") or [], selected_week)
    blocks = dedupe_items(items)
    skipped = sum(not item.get("weeks") for item in blocks)
    try:
        events = build_events(items, semester_start=semester_start, season=season)
    except UnsupportedScheduleDate as exc:
        return failure(
            "jwxt",
            "课表日期早于作息时间表的生效日期：" + str(exc),
            "内置作息表自 " + SCHEDULE_EFFECTIVE_DATE + " 起执行；请核对当时适用的作息表",
        )
    text = render_ics(events, calendar_name=name or "QFNU 课表")
    path = output
    dates = [event["start"][:8] for event in events]
    fields = {
        "semester": result.get("semester", ""),
        "week": result.get("week", ""),
        "season": season,
        "semester_start": semester_start,
        "first_date": dates[0][:4] + "-" + dates[0][4:6] + "-" + dates[0][6:] if dates else "",
        "last_date": max(dates)[:4] + "-" + max(dates)[4:6] + "-" + max(dates)[6:] if dates else "",
        "season_plan": season_plan(events),
        "course_blocks": len(blocks),
        "warnings": [f"已跳过 {skipped} 个周次不明的课程块，请核对原课表。"] if skipped else [],
        "events": len(events),
        "path": path,
        "url": result.get("url", ""),
        "dry_run": not confirm,
        "requires_confirmation": True,
    }
    if not confirm:
        fields["next"] = "确认上述起始日期、作息和事件数后，重新运行相同命令并追加 --confirm 写出文件"
        return success("jwxt", fields)
    try:
        with open(path, "w", encoding="utf-8", newline="") as handle:
            handle.write(text)
    except OSError as exc:
        return failure("jwxt", "cannot write ics: " + str(exc), "检查输出路径是否可写")
    fields["dry_run"] = False
    fields["requires_confirmation"] = False
    return success("jwxt", fields)
