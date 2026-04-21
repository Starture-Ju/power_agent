# adapters/env_api.py (only for test)
import os
import urllib

import requests
import json
import time
import jwt
import subprocess
from datetime import datetime


def get_weather_data(location: str) -> dict:
    """公共平台：气象平台API (真实接入和风天气 - 带健壮的错误处理)"""


    #身份认证环节,抛弃api_key(官方将于2027-01-01限制使用)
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

    # Generate JWT 获取口令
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


def get_coordinate(addrname: str) -> dict:
    """获取地址的经纬度 (高德 Web服务 API)"""
    host = "https://restapi.amap.com/v3/geocode/geo"
    params = {"key": os.getenv("AMAP_API_KEY"), "address": addrname}
    try:
        response = requests.get(host, params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"status": "0", "info": str(e)}


def get_route(origin_lnglat: str, destination_lnglat: str) -> dict:
    """获取驾车路线规划全量数据 (高德 Web服务 API)"""
    host = "https://restapi.amap.com/v3/direction/driving"
    params = {
        "key": os.getenv("AMAP_API_KEY"),
        "origin": origin_lnglat,
        "destination": destination_lnglat,
        "strategy": 10,
        "extensions": "all"
    }
    try:
        response = requests.get(host, params=params)
        response.raise_for_status()
        return response.json()
    except Exception as e:
        return {"status": "0", "info": str(e)}


def get_traffic_data(origin: str, destination: str) -> dict:
    """
    应急调度路况感知函数。
    严格对齐 StandardResponse 结构：status, code, message, data, meta
    """
    api_key = os.getenv("AMAP_API_KEY")

    # 统一封装基础 Meta 信息，保证每次返回都有时间戳和来源
    base_meta = {
        "source": "AMap_Realtime_API",
        "adapter": "env_api.get_traffic_data",
        "timestamp": datetime.now().isoformat()
    }

    if not api_key:
        return {
            "status": "error",
            "code": 401,
            "message": "未找到环境变量 AMAP_API_KEY，请检查系统配置。",
            "data": None,
            "meta": base_meta
        }

    try:
        # 1. 地址转经纬度
        origin_res = get_coordinate(origin)
        if origin_res.get("status") != "1" or not origin_res.get("geocodes"):
            return {
                "status": "error",
                "code": 400,
                "message": f"起点地址解析失败: {origin_res.get('info', '未知')}",
                "data": None,
                "meta": base_meta
            }
        origin_lnglat = origin_res["geocodes"][0]["location"]

        dest_res = get_coordinate(destination)
        if dest_res.get("status") != "1" or not dest_res.get("geocodes"): 
            return {
                "status": "error",
                "code": 400,
                "message": f"终点地址解析失败: {dest_res.get('info', '未知')}",
                "data": None,
                "meta": base_meta
            }
        dest_lnglat = dest_res["geocodes"][0]["location"]

        # 2. 获取路线规划全量数据
        route_res = get_route(origin_lnglat, dest_lnglat)
        if route_res.get("status") != "1" or not route_res.get("route", {}).get("paths"):
            return {
                "status": "error",
                "code": 502,
                "message": f"路线规划获取失败: {route_res.get('info', '未知')}",
                "data": None,
                "meta": base_meta
            }

        route_data = route_res["route"]
        path = route_data["paths"][0]

        # 3. 初始化提供给 AI 的数据结构
        ai_reference_data = {
            "route_summary": {
                "origin": origin,
                "destination": destination,
                "distance_km": round(float(path.get("distance", 0)) / 1000, 2),
                "estimated_time_min": int(path.get("duration", 0)) // 60,
                "tolls_yuan": path.get("tolls", "0"),
                "traffic_lights_count": path.get("traffic_lights", "0"),
                "restriction_status": "有限行路段，无法规避" if str(path.get("restriction")) == "1" else "路线无限行"
            },
            "traffic_analysis": {
                "total_congested_meters": 0,
                "overall_status": "未知",
                "condition_distribution": {"畅通": 0, "缓行": 0, "拥堵": 0, "严重拥堵": 0}
            },
            "cities_passed": [city.get("name") for city in path.get("cities", []) if city.get("name")],
            "navigation_steps": []
        }

        # 4. 深度解析路段与 TMC 实时路况
        worst_status_level = 0
        # 建立中文到数字等级的映射，用于比较出“最拥堵”的路况
        text_to_level_map = {"未知": 0, "畅通": 1, "缓行": 2, "拥堵": 3, "严重拥堵": 4}
        # 建立数字等级到中文的逆映射
        level_to_text_map = {0: "未知", 1: "畅通", 2: "缓行", 3: "拥堵", 4: "严重拥堵"}

        for step_idx, step in enumerate(path.get("steps", []), start=1):
            step_info = {
                "step_number": step_idx,
                "instruction": step.get("instruction", ""),
                "road_name": step.get("road") or "无名道路",
                "distance_m": step.get("distance", "0"),
                "traffic_detail": []
            }

            for tmc in step.get("tmcs", []):
                # 高德直接返回中文文本，例如 "畅通"
                tmc_status_text = str(tmc.get("status", "未知"))
                tmc_distance = int(tmc.get("distance", 0))

                # 将中文转换为数字等级用于比较 (如果遇到不在字典里的异常词，默认为0未知)
                current_level = text_to_level_map.get(tmc_status_text, 0)

                # 累加各项路况的里程
                if tmc_status_text in ai_reference_data["traffic_analysis"]["condition_distribution"]:
                    ai_reference_data["traffic_analysis"]["condition_distribution"][tmc_status_text] += tmc_distance

                # 记录整条路线中最差的路况等级
                if current_level > worst_status_level:
                    worst_status_level = current_level

                # 将异常路况记录到步骤详情中
                if tmc_status_text in ["缓行", "拥堵", "严重拥堵"]:
                    step_info["traffic_detail"].append(f"{tmc_distance}米{tmc_status_text}")
                    ai_reference_data["traffic_analysis"]["total_congested_meters"] += tmc_distance

            step_info["traffic_detail"] = "，".join(step_info["traffic_detail"]) if step_info["traffic_detail"] else "畅通"
            ai_reference_data["navigation_steps"].append(step_info)

        # 最后将最高数字等级转回中文文本，存入全局评价
        ai_reference_data["traffic_analysis"]["overall_status"] = level_to_text_map.get(worst_status_level, "未知")

        # 5. 成功时的标准返回
        return {
            "status": "success",
            "code": 200,
            "message": "路况数据解析成功",
            "data": ai_reference_data,
            "meta": base_meta
        }

    except Exception as e:
        # 6. 系统内部异常拦截
        return {
            "status": "error",
            "code": 500,
            "message": f"路况感知模块内部异常: {str(e)}",
            "data": None,
            "meta": base_meta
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
