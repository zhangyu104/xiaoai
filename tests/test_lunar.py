import datetime as dt
import re
import unittest

from backend.services.lunar import build_calendar_info


class LunarCalendarTests(unittest.TestCase):
    def test_ground_truth_lunar_dates_and_solar_terms(self) -> None:
        cases = [
            (dt.date(2025, 1, 29), "正月初一", None, "大寒", "1月29日 星期三"),
            (dt.date(2025, 7, 25), "闰六月初一", None, "大暑", "7月25日 星期五"),
            (dt.date(2026, 2, 17), "正月初一", None, "立春", "2月17日 星期二"),
            (dt.date(2026, 11, 22), "十月十四", "小雪", "小雪", "11月22日 星期日"),
            (dt.date(2026, 12, 3), "十月廿五", None, "小雪", "12月3日 星期四"),
            (dt.date(2026, 12, 7), "十月廿九", "大雪", "大雪", "12月7日 星期一"),
            (dt.date(2026, 12, 9), "冬月初一", None, "大雪", "12月9日 星期三"),
            (dt.date(2026, 12, 22), "冬月十四", "冬至", "冬至", "12月22日 星期二"),
            (dt.date(2027, 2, 6), "正月初一", None, "立春", "2月6日 星期六"),
        ]
        for date_val, exp_lunar, exp_today_term, exp_current_term, exp_gregorian in cases:
            with self.subTest(date=date_val.isoformat()):
                info = build_calendar_info(date_val, solar_term_display_mode="today_or_current")
                self.assertEqual(info["lunar_month_day"], exp_lunar)
                self.assertEqual(info["solar_term_today"], exp_today_term)
                self.assertEqual(info["solar_term_current"], exp_current_term)
                self.assertEqual(info["gregorian_text"], exp_gregorian)
                self.assertEqual(info["lunar_text"], f"{exp_lunar} {exp_current_term}")

    def test_today_only_solar_term_mode(self) -> None:
        non_term = build_calendar_info(dt.date(2026, 12, 3), solar_term_display_mode="today_only")
        self.assertEqual(non_term["solar_term_display"], "")
        self.assertEqual(non_term["lunar_text"], "十月廿五")

        term_day = build_calendar_info(dt.date(2026, 12, 7), solar_term_display_mode="today_only")
        self.assertEqual(term_day["solar_term_display"], "大雪")
        self.assertEqual(term_day["lunar_text"], "十月廿九 大雪")

    def test_january_before_xiaohan_uses_previous_winter_solstice(self) -> None:
        info = build_calendar_info(dt.date(2026, 1, 2), solar_term_display_mode="today_or_current")
        self.assertEqual(info["solar_term_current"], "冬至")
        self.assertIsNone(info["solar_term_today"])

    def test_no_time_strings_present(self) -> None:
        info = build_calendar_info(dt.date(2026, 12, 3))
        serialized = str(info)
        self.assertIsNone(re.search(r"\b\d{1,2}:\d{2}\b", serialized))
        self.assertNotIn("time", info)


if __name__ == "__main__":
    unittest.main()
