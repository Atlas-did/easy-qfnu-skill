"""ICS 导出与作息时间表的单元测试（属于 jwxt export 功能）。"""

import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

class TimeslotTest(unittest.TestCase):
    """官方作息表：节次 -> 时钟时间。"""

    def test_span_sections(self):
        from qfnu.timeslots import span_for_sections

        self.assertEqual(span_for_sections([1, 2]), ("08:05", "09:30"))
        self.assertEqual(span_for_sections([3, 4, 5]), ("09:50", "12:00"))
        self.assertEqual(span_for_sections([6, 7, 8]), ("14:00", "16:25"))
        self.assertEqual(span_for_sections([10, 11]), ("19:00", "20:25"))

    def test_summer_afternoon_differs(self):
        from qfnu.timeslots import span_for_sections

        self.assertEqual(span_for_sections([6, 7, 8], "summer"), ("14:30", "16:55"))
        # 上午两季相同
        self.assertEqual(span_for_sections([1, 2], "summer"), ("08:05", "09:30"))

    def test_season_boundaries(self):
        from qfnu.timeslots import season_for_date

        expected = {
            "2027-04-30": "winter",
            "2027-05-01": "summer",
            "2027-10-01": "summer",
            "2027-10-02": "winter",
        }
        for day, season in expected.items():
            with self.subTest(day=day):
                self.assertEqual(season_for_date(day), season)

    def test_unknown_sections(self):
        from qfnu.timeslots import span_for_sections

        self.assertIsNone(span_for_sections([99]))
        self.assertIsNone(span_for_sections([]))


class IcsExportTest(unittest.TestCase):
    """ICS 输出：结构合法、去重有效、事件数正确。"""

    def _items(self):
        return [
            {"course_name": "数学分析3", "day": "周二", "sections": [1, 2],
             "weeks": [1, 2], "room": "数学楼101", "teacher": "刘存明"},
            # 跨大节重复：教务在两个网格行重复给出同一条
            {"course_name": "数学分析3", "day": "周二", "sections": [1, 2],
             "weeks": [1, 2], "room": "数学楼101", "teacher": "刘存明"},
        ]

    def test_dedupe_removes_grid_span_duplicates(self):
        from qfnu.export import build_events, dedupe_items

        self.assertEqual(len(dedupe_items(self._items())), 1)
        self.assertEqual(len(build_events(self._items(), "2026-09-21")), 2)

    def test_ics_structure_is_valid(self):
        from qfnu.export import build_events, render_ics

        text = render_ics(build_events(self._items(), "2026-09-21"), calendar_name="测试")
        self.assertTrue(text.startswith("BEGIN:VCALENDAR\r\n"))
        self.assertTrue(text.endswith("END:VCALENDAR\r\n"))
        self.assertEqual(text.count("BEGIN:VEVENT"), text.count("END:VEVENT"))
        self.assertEqual(text.count("BEGIN:VEVENT"), 2)
        # 每行不得超过 75 字节（RFC 5545 折行）
        for line in text.encode("utf-8").split(b"\r\n"):
            self.assertLessEqual(len(line), 75)
        # 不带 TZID 的裸时间不应出现
        self.assertIn("DTSTART;TZID=Asia/Shanghai:", text)

    def test_event_times_match_official_table(self):
        from qfnu.export import build_events

        events = build_events(self._items(), semester_start="2026-09-21")
        self.assertEqual(events[0]["start"], "20260922T080500")
        self.assertEqual(events[0]["end"], "20260922T093000")

    def test_season_transitions_and_overrides(self):
        from qfnu.export import build_events
        from qfnu.jwxt import parse_jwxt_command

        self.assertIsNone(parse_jwxt_command("export", ["--season", "auto"])[1])
        for monday, weekday, expected in [("2027-04-19", "周六", ["140000", "143000"]),
                                          ("2027-09-27", "周五", ["143000", "140000"])]:
            item = dict(self._items()[0], day=weekday, sections=[6])
            for mode, clocks in [("auto", expected), ("winter", ["140000"] * 2), ("summer", ["143000"] * 2)]:
                with self.subTest(monday=monday, mode=mode):
                    events = build_events([item], monday, mode)
                    self.assertEqual([e["start"].split("T")[1] for e in events], clocks)

    def test_stable_distinct_uids(self):
        import subprocess

        item = self._items()[0]
        items = [item, dict(item, teacher="另一位教师"), dict(item, weeks=[1])]
        script = ("import sys,json; from qfnu.export import build_events; "
                  "print(json.dumps([e['uid'] for e in build_events(json.load(sys.stdin), '2026-09-21')]))")
        results = [subprocess.check_output([sys.executable, "-c", script], input=json.dumps(items),
                   text=True, env=dict(os.environ, PYTHONHASHSEED=seed, PYTHONPATH=sys.path[0]))
                   for seed in ("1", "2")]
        self.assertEqual(results[0], results[1])
        uids = json.loads(results[0])
        self.assertEqual(len(uids), 4)
        self.assertEqual(len(set(uids)), 4)

    def test_unknown_weeks_reported_and_timestamp_is_utc(self):
        from datetime import datetime, timezone
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from qfnu.export import export_ics

        items = self._items() + [dict(self._items()[0], weeks=[])]
        with TemporaryDirectory() as directory, patch("qfnu.export.fetch_schedule",
                return_value={"ok": True, "items": items}):
            path = Path(directory) / "test.ics"
            before = datetime.now(timezone.utc).replace(microsecond=0)
            result = export_ics(None, "", "", "", str(path), "2026-09-21", "winter", "课表", True)
            after = datetime.now(timezone.utc)
            self.assertEqual(result["events"], 2)
            self.assertIn("1 个周次不明", result["warnings"][0])
            stamps = [line[8:] for line in path.read_text(encoding="utf-8").splitlines() if line.startswith("DTSTAMP:")]
            self.assertEqual(len(stamps), 2)
            for stamp in stamps:
                self.assertTrue(before <= datetime.strptime(stamp, "%Y%m%dT%H%M%SZ").replace(tzinfo=timezone.utc) <= after)

    def test_export_only_options(self):
        from qfnu.jwxt import parse_jwxt_command

        for option, value in [("--name", "课表"), ("--season", "summer"), ("--semester-start", "2026-09-21")]:
            self.assertIsNone(parse_jwxt_command("export", [option, value])[1])
            self.assertIsNotNone(parse_jwxt_command("grades", [option, value])[1])

    def test_auto_start_uses_current_week_not_query_week(self):
        from datetime import date
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from qfnu.export import export_ics

        with TemporaryDirectory() as directory, patch("qfnu.export.fetch_teaching_week", return_value=({"current": 3}, None)), patch("qfnu.export.campus_today", return_value=date(2027, 1, 3)), patch("qfnu.export.fetch_schedule", return_value={"ok": True, "items": self._items()}):
            path = Path(directory) / "schedule.ics"
            result = export_ics(None, "", "1", "", str(path), "", "winter", "", True)
            self.assertEqual(result["semester_start"], "2026-12-14")
            self.assertIn("DTSTART;TZID=Asia/Shanghai:20261215T080500", path.read_text(encoding="utf-8"))

    def test_unresolved_start_stops_before_fetch_or_write(self):
        from unittest.mock import patch
        from qfnu.export import export_ics
        from qfnu.jwxt_auth import WEEK_MANUAL_HINT

        with patch("qfnu.export.fetch_teaching_week", return_value=(None, {"ok": False, "hint": WEEK_MANUAL_HINT})) as fetch, patch("qfnu.export.fetch_schedule") as schedule:
            for semester, start in [("", ""), ("2024-2025-1", ""), ("", "2027-01-03")]:
                result = export_ics(None, semester, "", "", "unused.ics", start, "winter", "")
                self.assertFalse(result["ok"])
                self.assertIn("--semester-start", result["hint"])
            fetch.assert_called_once()
            schedule.assert_not_called()

    def test_export_previews_before_writing_and_confirms(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from qfnu.export import export_ics

        item = dict(self._items()[0], day="周一", sections=[6], weeks=[1, 3])
        fetched = {"ok": True, "items": [item], "semester": "", "week": "", "url": ""}
        with TemporaryDirectory() as directory, patch(
            "qfnu.export.fetch_schedule", return_value=fetched
        ):
            path = Path(directory) / "schedule.ics"
            args = (None, "", "", "", str(path), "2027-04-19", "auto", "课表")
            preview = export_ics(*args)
            self.assertTrue(preview["ok"])
            self.assertTrue(preview["dry_run"])
            self.assertTrue(preview["requires_confirmation"])
            self.assertFalse(path.exists())
            self.assertEqual(
                preview["season_plan"],
                [
                    {
                        "season": "winter",
                        "events": 1,
                        "first_date": "2027-04-19",
                        "last_date": "2027-04-19",
                    },
                    {
                        "season": "summer",
                        "events": 1,
                        "first_date": "2027-05-03",
                        "last_date": "2027-05-03",
                    },
                ],
            )
            self.assertIn("--confirm", preview["next"])

            written = export_ics(*args, True)
            self.assertTrue(written["ok"])
            self.assertFalse(written["dry_run"])
            self.assertFalse(written["requires_confirmation"])
            self.assertTrue(path.exists())

    def test_export_rejects_dates_before_schedule_took_effect(self):
        from unittest.mock import patch
        from qfnu.export import export_ics

        fetched = {"ok": True, "items": self._items(), "semester": "", "week": "", "url": ""}
        with patch("qfnu.export.fetch_schedule", return_value=fetched):
            result = export_ics(None, "", "", "", "unused.ics", "2026-06-01", "auto", "")
        self.assertFalse(result["ok"])
        self.assertIn("生效日期", result["error"])

    def test_cli_requires_confirm_to_write_export(self):
        import io
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from qfnu.jwxt import run_jwxt

        fetched = {"ok": True, "items": self._items(), "semester": "", "week": "", "url": ""}
        with TemporaryDirectory() as directory, patch(
            "qfnu.jwxt.prepare_client", return_value=object()
        ), patch("qfnu.export.fetch_schedule", return_value=fetched):
            path = Path(directory) / "schedule.ics"
            args = [
                "export",
                "--semester-start",
                "2026-09-21",
                "--season",
                "winter",
                "--out",
                str(path),
            ]
            preview_out = io.StringIO()
            self.assertEqual(run_jwxt(args, preview_out), 0)
            self.assertTrue(json.loads(preview_out.getvalue())["dry_run"])
            self.assertFalse(path.exists())

            confirmed_out = io.StringIO()
            self.assertEqual(run_jwxt(args + ["--confirm"], confirmed_out), 0)
            self.assertFalse(json.loads(confirmed_out.getvalue())["dry_run"])
            self.assertTrue(path.exists())

    def test_week_filter_limits_exported_events(self):
        from pathlib import Path
        from tempfile import TemporaryDirectory
        from unittest.mock import patch
        from qfnu.export import export_ics

        items = [
            dict(self._items()[0], weeks=[1, 3]),
            dict(self._items()[0], course_name="另一门课", weeks=[2]),
        ]
        fetched = {"ok": True, "items": items, "semester": "", "week": "3", "url": ""}
        with TemporaryDirectory() as directory, patch(
            "qfnu.export.fetch_schedule", return_value=fetched
        ):
            path = Path(directory) / "week3.ics"
            result = export_ics(
                None,
                "",
                "03",
                "",
                str(path),
                "2026-09-21",
                "auto",
                "",
                True,
            )
            self.assertTrue(result["ok"])
            self.assertEqual(result["week"], "3")
            self.assertEqual(result["events"], 1)
            self.assertIn("DTSTART;TZID=Asia/Shanghai:20261006T080500", path.read_text(encoding="utf-8"))
            self.assertNotIn("20260922T080500", path.read_text(encoding="utf-8"))

    def test_invalid_export_week_stops_before_fetch(self):
        from unittest.mock import patch
        from qfnu.export import export_ics

        with patch("qfnu.export.resolve_semester_start") as resolve, patch(
            "qfnu.export.fetch_schedule"
        ) as fetch:
            for week in ("0", "-1", "1.5", "abc"):
                with self.subTest(week=week):
                    result = export_ics(None, "", week, "", "unused.ics", "", "auto", "")
                    self.assertFalse(result["ok"])
                    self.assertIn("正整数", result["error"])
            resolve.assert_not_called()
            fetch.assert_not_called()
