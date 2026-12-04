"""纯 Python 农历与二十四节气计算引擎（1900–2100），严格不包含任何时分秒输出。"""

from __future__ import annotations

import datetime as dt
import math
from functools import lru_cache
from typing import Dict, List, Optional, Tuple
from zoneinfo import ZoneInfo, ZoneInfoNotFoundError

# 1900-2100 年农历压缩数据表（每年 20 bit：
# bit 0..3: 闰月月份 (0 表示无闰月)
# bit 4..15: 1-12 月大小月 (1=30天, 0=29天, 高位为1月)
# bit 16: 闰月大小 (1=30天, 0=29天)
# 基准日：1900-01-31 为 农历 1900 年正月初一
LUNAR_INFO: Tuple[int, ...] = (
    0x04BD8, 0x04AE0, 0x0A570, 0x054D5, 0x0D260, 0x0D950, 0x16554, 0x056A0, 0x09AD0, 0x055D2,  # 1900-1909
    0x04AE0, 0x0A5B6, 0x0A4D0, 0x0D250, 0x1D255, 0x0B540, 0x0D6A0, 0x0ADA2, 0x095B0, 0x14977,  # 1910-1919
    0x04970, 0x0A4B0, 0x0B4B5, 0x06A50, 0x06D40, 0x1AB54, 0x02B60, 0x09570, 0x052F2, 0x04970,  # 1920-1929
    0x06566, 0x0D4A0, 0x0EA50, 0x06E95, 0x05AD0, 0x02B60, 0x186E3, 0x092E0, 0x1C8D7, 0x0C950,  # 1930-1939
    0x0D4A0, 0x1D8A6, 0x0B550, 0x056A0, 0x1A5B4, 0x025D0, 0x092D0, 0x0D2B2, 0x0A950, 0x0B557,  # 1940-1949
    0x06CA0, 0x0B550, 0x15355, 0x04DA0, 0x0A5B0, 0x14573, 0x052B0, 0x0A9A8, 0x0E950, 0x06AA0,  # 1950-1959
    0x0AEA6, 0x0AB50, 0x04B60, 0x0AAE4, 0x0A570, 0x05260, 0x0F263, 0x0D950, 0x05B57, 0x056A0,  # 1960-1969
    0x096D0, 0x04DD5, 0x04AD0, 0x0A4D0, 0x0D4D4, 0x0D250, 0x0D558, 0x0B540, 0x0B6A0, 0x195A6,  # 1970-1979
    0x095B0, 0x049B0, 0x0A974, 0x0A4B0, 0x0B27A, 0x06A50, 0x06D40, 0x0AF46, 0x0AB60, 0x09570,  # 1980-1989
    0x04AF5, 0x04970, 0x064B0, 0x074A3, 0x0EA50, 0x06B58, 0x055C0, 0x0AB60, 0x096D5, 0x092E0,  # 1990-1999
    0x0C960, 0x0D954, 0x0D4A0, 0x0DA50, 0x07552, 0x056A0, 0x0ABB7, 0x025D0, 0x092D0, 0x0CAB5,  # 2000-2009
    0x0A950, 0x0B4A0, 0x0BAA4, 0x0AD50, 0x055D9, 0x04BA0, 0x0A5B0, 0x15176, 0x052B0, 0x0A930,  # 2010-2019
    0x07954, 0x06AA0, 0x0AD50, 0x05B52, 0x04B60, 0x0A6E6, 0x0A4E0, 0x0D260, 0x0EA65, 0x0D530,  # 2020-2029
    0x05AA0, 0x076A3, 0x096D0, 0x04AFB, 0x04AD0, 0x0A4D0, 0x1D0B6, 0x0D250, 0x0D520, 0x0DD45,  # 2030-2039
    0x0B5A0, 0x056D0, 0x055B2, 0x049B0, 0x0A577, 0x0A4B0, 0x0AA50, 0x1B255, 0x06D20, 0x0ADA0,  # 2040-2049
    0x14B63, 0x09370, 0x049F8, 0x04970, 0x064B0, 0x168A6, 0x0EA50, 0x06B20, 0x1A6C4, 0x0AAE0,  # 2050-2059
    0x0A2E0, 0x0D2E3, 0x0C960, 0x0D557, 0x0D4A0, 0x0DA50, 0x05D55, 0x056A0, 0x0A6D0, 0x055D4,  # 2060-2069
    0x052D0, 0x0A9B8, 0x0A950, 0x0B4A0, 0x0B6A6, 0x0AD50, 0x055A0, 0x0ABA4, 0x0A5B0, 0x052B0,  # 2070-2079
    0x0B273, 0x06930, 0x07337, 0x06AA0, 0x0AD50, 0x14B55, 0x04B60, 0x0A570, 0x054E4, 0x0D160,  # 2080-2089
    0x0E968, 0x0D520, 0x0DAA0, 0x16AA6, 0x056D0, 0x04AE0, 0x0A9D4, 0x0A2D0, 0x0D150, 0x0F252,  # 2090-2099
    0x0D520,  # 2100
)

LUNAR_BASE_DATE = dt.date(1900, 1, 31)
WEEKDAY_NAMES = ("星期一", "星期二", "星期三", "星期四", "星期五", "星期六", "星期日")
LUNAR_MONTH_NAMES = ("正", "二", "三", "四", "五", "六", "七", "八", "九", "十", "冬", "腊")
LUNAR_DAY_TENS = ("初", "十", "廿", "三")
LUNAR_DAY_DIGITS = ("", "一", "二", "三", "四", "五", "六", "七", "八", "九", "十")
HEAVENLY_STEMS = ("甲", "乙", "丙", "丁", "戊", "己", "庚", "辛", "壬", "癸")
EARTHLY_BRANCHES = ("子", "丑", "寅", "卯", "辰", "巳", "午", "未", "申", "酉", "戌", "亥")

# 二十四节气按公历年内顺序及对应的太阳视黄经角度（度）
SOLAR_TERMS_YEAR_ORDER: Tuple[Tuple[str, int], ...] = (
    ("小寒", 285),
    ("大寒", 300),
    ("立春", 315),
    ("雨水", 330),
    ("惊蛰", 345),
    ("春分", 0),
    ("清明", 15),
    ("谷雨", 30),
    ("立夏", 45),
    ("小满", 60),
    ("芒种", 75),
    ("夏至", 90),
    ("小暑", 105),
    ("大暑", 120),
    ("立秋", 135),
    ("处暑", 150),
    ("白露", 165),
    ("秋分", 180),
    ("寒露", 195),
    ("霜降", 210),
    ("立冬", 225),
    ("小雪", 240),
    ("大雪", 255),
    ("冬至", 270),
)


def _leap_month(year: int) -> int:
    return LUNAR_INFO[year - 1900] & 0xF


def _leap_days(year: int) -> int:
    if _leap_month(year):
        return 30 if (LUNAR_INFO[year - 1900] & 0x10000) else 29
    return 0


def _month_days(year: int, month: int) -> int:
    return 30 if (LUNAR_INFO[year - 1900] & (0x10000 >> month)) else 29


def _lunar_year_days(year: int) -> int:
    days = 348
    info = LUNAR_INFO[year - 1900]
    mask = 0x8000
    while mask > 0x8:
        if info & mask:
            days += 1
        mask >>= 1
    return days + _leap_days(year)


def _format_lunar_day(day: int) -> str:
    if day == 10:
        return "初十"
    if day == 20:
        return "二十"
    if day == 30:
        return "三十"
    return LUNAR_DAY_TENS[day // 10] + LUNAR_DAY_DIGITS[day % 10]


def _format_lunar_month(month: int, is_leap: bool) -> str:
    prefix = "闰" if is_leap else ""
    return f"{prefix}{LUNAR_MONTH_NAMES[month - 1]}月"


def solar_to_lunar(target_date: dt.date) -> Dict[str, object]:
    """将公历日期 (1900-01-31 ~ 2100-12-31) 转换为农历信息。"""
    if target_date < LUNAR_BASE_DATE or target_date.year > 2100:
        raise ValueError(f"Unsupported date for lunar conversion: {target_date}")

    offset = (target_date - LUNAR_BASE_DATE).days
    lunar_year = 1900
    while lunar_year < 2101 and offset > 0:
        year_days = _lunar_year_days(lunar_year)
        if offset < year_days:
            break
        offset -= year_days
        lunar_year += 1

    if offset < 0:
        lunar_year -= 1
        offset += _lunar_year_days(lunar_year)

    leap = _leap_month(lunar_year)
    is_leap = False
    lunar_month = 1

    for m in range(1, 13):
        if leap > 0 and m == (leap + 1) and not is_leap:
            m_days = _leap_days(lunar_year)
            is_leap = True
            if offset < m_days:
                lunar_month = leap
                break
            offset -= m_days
            is_leap = False

        m_days = _month_days(lunar_year, m)
        if offset < m_days:
            lunar_month = m
            break
        offset -= m_days

    lunar_day = offset + 1
    month_text = _format_lunar_month(lunar_month, is_leap)
    day_text = _format_lunar_day(lunar_day)
    stem = HEAVENLY_STEMS[(lunar_year - 4) % 10]
    branch = EARTHLY_BRANCHES[(lunar_year - 4) % 12]

    return {
        "lunar_year": lunar_year,
        "lunar_month": lunar_month,
        "lunar_day": lunar_day,
        "is_leap": is_leap,
        "ganzhi_year": f"{stem}{branch}",
        "lunar_month_day": f"{month_text}{day_text}",
    }


def _apparent_solar_longitude(jde: float) -> float:
    """基于 Jean Meeus 天文算法计算太阳视黄经（单位：度，[0, 360)）。"""
    t = (jde - 2451545.0) / 36525.0
    l0 = (280.46646 + 36000.76983 * t + 0.0003032 * t * t) % 360.0
    m = 357.52911 + 35999.05029 * t - 0.0001537 * t * t
    m_rad = math.radians(m)
    c = (
        (1.914602 - 0.004817 * t - 0.000014 * t * t) * math.sin(m_rad)
        + (0.019993 - 0.000101 * t) * math.sin(2.0 * m_rad)
        + 0.000289 * math.sin(3.0 * m_rad)
    )
    true_long = l0 + c
    omega = 125.04 - 1934.136 * t
    apparent = true_long - 0.00569 - 0.00478 * math.sin(math.radians(omega))
    return apparent % 360.0


def _angle_diff(a: float, b: float) -> float:
    return (a - b + 180.0) % 360.0 - 180.0


def _jde_to_beijing_date(jde: float) -> dt.date:
    # JDE 2451545.0 == 2000-01-01 12:00:00 TT (~UTC)
    # 近似 ΔT 69s 对以整日为单位的节气日期影响仅在子夜几十秒边缘，此处转为北京时间 UTC+8
    unix_days = jde - 2440587.5
    utc_dt = dt.datetime(1970, 1, 1, tzinfo=dt.timezone.utc) + dt.timedelta(days=unix_days)
    # 减去约 69 秒 ΔT 偏移以逼近 UT1/UTC
    utc_dt -= dt.timedelta(seconds=69)
    bj_dt = utc_dt + dt.timedelta(hours=8)
    return bj_dt.date()


@lru_cache(maxsize=64)
def get_year_solar_terms(year: int) -> List[Tuple[dt.date, str]]:
    """计算指定公历年全部 24 节气（北京时间日期，按时间升序返回）。"""
    results: List[Tuple[dt.date, str]] = []
    # 从该年 1 月 1 日 00:00 UTC 的 JDE 出发
    jan1_utc = dt.datetime(year, 1, 1, 0, 0, tzinfo=dt.timezone.utc)
    jan1_jde = 2440587.5 + jan1_utc.timestamp() / 86400.0

    for idx, (name, target_deg) in enumerate(SOLAR_TERMS_YEAR_ORDER):
        # 粗估 JDE（小寒约在 1 月 5 日，此后每 15.218 天一个节气）
        jde = jan1_jde + 4.5 + idx * 15.2184
        # 牛顿迭代求解精确视黄经时刻（360 度 / 365.2422 天 ≈ 0.985647 度/天）
        for _ in range(10):
            lon = _apparent_solar_longitude(jde)
            diff = _angle_diff(lon, float(target_deg))
            if abs(diff) < 1e-6:
                break
            jde -= diff / 0.98564736
        results.append((_jde_to_beijing_date(jde), name))

    return results


def get_solar_term_info(target_date: dt.date) -> Tuple[Optional[str], str]:
    """返回 (当天节气或None, 当前所处最近节气)。"""
    year_terms = get_year_solar_terms(target_date.year)
    today_term: Optional[str] = None
    current_term: Optional[str] = None

    for term_date, term_name in year_terms:
        if term_date == target_date:
            today_term = term_name
        if term_date <= target_date:
            current_term = term_name

    if current_term is None:
        # 1 月初小寒之前，处于上一年冬至节气内
        prev_terms = get_year_solar_terms(target_date.year - 1)
        current_term = prev_terms[-1][1]

    return today_term, current_term


def _resolve_today_in_timezone(timezone_name: str) -> dt.date:
    """安全获取指定时区的当前日期，Windows 缺失 tzdata 时提供 Asia/Shanghai 兜底。"""
    try:
        return dt.datetime.now(ZoneInfo(timezone_name)).date()
    except ZoneInfoNotFoundError:
        if timezone_name == "Asia/Shanghai":
            tz = dt.timezone(dt.timedelta(hours=8))
            return dt.datetime.now(tz).date()
        return dt.datetime.now().date()


def build_calendar_info(
    target_date: Optional[dt.date] = None,
    timezone_name: str = "Asia/Shanghai",
    solar_term_display_mode: str = "today_or_current",
) -> Dict[str, object]:
    """构建适老化日历信息（严格不含任何时分秒字段）。"""
    if target_date is None:
        target_date = _resolve_today_in_timezone(timezone_name)

    weekday_text = WEEKDAY_NAMES[target_date.weekday()]
    gregorian_text = f"{target_date.month}月{target_date.day}日 {weekday_text}"

    lunar = solar_to_lunar(target_date)
    solar_term_today, solar_term_current = get_solar_term_info(target_date)

    display_term = ""
    if solar_term_display_mode == "today_only":
        display_term = solar_term_today or ""
    else:
        display_term = solar_term_today or solar_term_current

    lunar_month_day = str(lunar["lunar_month_day"])
    lunar_text = f"{lunar_month_day} {display_term}".strip()

    return {
        "date": target_date.isoformat(),
        "month": target_date.month,
        "day": target_date.day,
        "weekday": weekday_text,
        "gregorian_text": gregorian_text,
        "lunar_year": lunar["lunar_year"],
        "ganzhi_year": lunar["ganzhi_year"],
        "lunar_month_day": lunar_month_day,
        "solar_term_today": solar_term_today,
        "solar_term_current": solar_term_current,
        "solar_term_display": display_term,
        "lunar_text": lunar_text,
    }
