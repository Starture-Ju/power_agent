# adapters/env_api.py

def get_weather_data(location: str) -> dict:
    """公共平台：气象平台API (模拟和风天气)"""
    return {
        "status": "success",
        "data": {
            "source": "QWeather",
            "location": location,
            "condition": "雷阵雨",
            "temperature_celsius": 32,
            "wind_level": 8,
            "risk_warning": "存在强对流天气，绝缘设备闪络风险增加"
        }
    }

def get_traffic_data(origin: str, destination: str) -> dict:
    """公共平台：交通路况API (模拟高德地图)"""
    return {
        "status": "success",
        "data": {
            "source": "AMap",
            "route": f"{origin} -> {destination}",
            "distance_km": 15.2,
            "estimated_time_min": 55,
            "traffic_status": "严重拥堵",
            "suggestion": "建议抢修车辆开启警示灯或请求交警协助"
        }
    }

def get_renewable_energy_data() -> dict:
    """外部数据：新能源出力数据 (模拟)"""
    return {
        "status": "success",
        "data": {
            "wind_power_output_mw": 120,
            "solar_power_output_mw": 45,
            "grid_stability_impact": "low"
        }
    }