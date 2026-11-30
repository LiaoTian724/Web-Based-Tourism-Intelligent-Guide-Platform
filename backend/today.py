"""澳门今日出行数据接口：实时天气与官方出行信息。"""

from datetime import datetime
from math import isfinite
from urllib.error import URLError
from urllib.request import Request, urlopen
from xml.etree import ElementTree as ET

from django.core.cache import cache
from django.http import JsonResponse
from django.utils import timezone
from django.views.decorators.http import require_GET

# 澳门气象局实时天气 XML
WEATHER_FEED = "https://xml.smg.gov.mo/c_actual_brief.xml"


# 天气描述转换
CONDITIONS = {
    "天晴": "晴",
    "多雲": "多云",
    "陰天": "阴天",
    "密雲": "阴天",
    "驟雨": "阵雨",
    "雷暴": "雷暴",
    "間晴": "间晴",
}


def parse_weather(xml_data):
    """解析气象局 XML 数据。"""

    root = ET.fromstring(xml_data)
    report = root.find("Custom")

    if report is None:
        raise ValueError("Missing weather report")

    # 观测时间
    observed_text = report.findtext("ValidFor", "").strip()
    observed_at = datetime.strptime(observed_text, "%Y-%m-%d %H:%M")
    observed_at = timezone.make_aware(observed_at, timezone.get_current_timezone())

    temperature = float(report.findtext("Temperature/Value", ""))  # 温度
    humidity = float(report.findtext("Humidity/Value", ""))  # 湿度
    label = report.findtext("Icon/IconDescription", "").strip()  # 天气状况

    # 数据验证
    if not isfinite(temperature):
        raise ValueError("Invalid temperature")

    if not isfinite(humidity) or not 0 <= humidity <= 100:
        raise ValueError("Invalid humidity")

    return {
        "observed_at": observed_at.isoformat(),
        "temperature": temperature,
        "humidity": humidity,
        "condition": CONDITIONS.get(label, label) or "实况观测",
    }


def get_weather():
    """获取天气数据，并缓存 300 秒。"""

    def load():
        try:
            request = Request(WEATHER_FEED, headers={"Accept": "application/xml"})
            with urlopen(request, timeout=5) as response:
                xml_data = response.read(
                    32000
                )  # 读取服务器返回的数据，最多读取 32000 字节。

            return parse_weather(xml_data)

        except (
            URLError,
            OSError,
            ET.ParseError,
            ValueError,
        ):
            return None

    # 缓存 5 分钟
    data = cache.get_or_set("macau-weather-v1", load, 300)

    # 天气服务不可用
    if data is None:
        return {
            "status": "unavailable",
        }

    return data


@require_GET
def today(request):
    """澳门今日出行 API。"""
    return JsonResponse(
        {
            "date": timezone.localdate().isoformat(),
            "weather": get_weather(),
        }
    )
