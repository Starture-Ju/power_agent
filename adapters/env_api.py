# adapters/env_api.py (only for test)
import os
import requests
import json
import time
import jwt
import subprocess


def get_weather_data(location: str) -> dict:
    """公共平台：气象平台API (真实接入和风天气 - 带健壮的错误处理)"""

    private_key = os.getenv("QWEATHER_KEY")
    if not private_key:
        return {"status": "error", "data": "未找到配置的 QWEATHER_KEY"}

    payload = {
        'iat': int(time.time()) - 30,
        'exp': int(time.time()) + 900,
        'sub': os.getenv("PROJECT_ID")
    }
    headers = {
        'kid': os.getenv("KEY_ID")
    }

    # Generate JWT
    encoded_jwt = jwt.encode(payload, private_key, algorithm='EdDSA', headers = headers)


    try:
        # 第一步：获取城市 ID
        geo_url = f"https://{os.getenv('QHOST')}/geo/v2/city/lookup?location={location}"
        curl_command = [
            "curl", "-s", "--compressed",
            "-H", f"Authorization: Bearer {encoded_jwt}",
            geo_url,
            "-o", "weatherID.json"
        ]
        subprocess.run(curl_command, check=True)
        try:
            with open("weatherID.json", "r", encoding="utf-8") as f:
                geo_res = json.load(f)
        except FileNotFoundError:
            print("❌ 找不到文件，可能是 curl 执行失败了。")
        except json.JSONDecodeError:
            print("❌ JSON 解析失败，文件里可能不是合法的数据。")
        if geo_res.get("code") != "200" or not geo_res.get("location"):
            return {"status": "error", "data": f"无法解析该地理位置: {location}, 接口响应: {geo_res}"}

        location_id = geo_res["location"][0]["id"]
        location_name = geo_res["location"][0]["name"]

        # 第二步：获取天气
        weather_url = f"https://{os.getenv('QHOST')}/v7/weather/now?location={location_id}"
        curl_command = [
            "curl", "-s", "--compressed",
            "-H", f"Authorization: Bearer {encoded_jwt}",
            weather_url,
            "-o", "weatherData.json"
        ]
        subprocess.run(curl_command, check=True)
        try:
            with open("weatherData.json", "r", encoding="utf-8") as f:
                weather_res = json.load(f)
        except FileNotFoundError:
            print("❌ 找不到文件，可能是 curl 执行失败了。")
        except json.JSONDecodeError:
            print("❌ JSON 解析失败，文件里可能不是合法的数据。")
        if weather_res.get("code") != "200" or not geo_res.get("location"):
            return {"status": "error", "data": f"无法解析该地理位置: {location}, 接口响应: {geo_res}"}


        if weather_res.get("code") != "200":
            return {"status": "error", "data": f"获取天气数据失败, 接口响应: {weather_res}"}

        now_data = weather_res["now"]
        condition = now_data.get("text")
        wind_level = float(now_data.get("windScale", 0))

        # 语义补强
        risk_warning = "正常天气，无明显外力风险"
        if "雨" in condition or "雪" in condition or "雷" in condition:
            risk_warning = f"存在{condition}天气，绝缘设备闪络风险增加"
        if wind_level >= 6:
            risk_warning += "；风力较大，需防范异物短路风险"

        return {
            "status": "success",
            "data": {
                "source": "QWeather",
                "location": location_name,
                "condition": condition,
                "temperature_celsius": float(now_data.get("temp", 0)),
                "wind_level": wind_level,
                "risk_warning": risk_warning
            }
        }
    except requests.exceptions.RequestException as e:
        return {"status": "error", "data": f"网络请求失败 (请检查网络或代理): {str(e)}"}
    except Exception as e:
        return {"status": "error", "data": f"代码执行异常: {str(e)}"}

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
