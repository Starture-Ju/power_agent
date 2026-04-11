import os
import sys
import requests
from typing import List, Dict, Any

from langchain_openai import ChatOpenAI
from langchain_core.tools import tool
from langchain_core.messages import HumanMessage, AIMessage, ToolMessage

from dotenv import load_dotenv

# ==========================================
# 0. 初始化配置
# ==========================================
load_dotenv()

PPIO_API_KEY = os.getenv("PPIO_API_KEY")
PPIO_BASE_URL = os.getenv("PPIO_BASE_URL", "https://api.ppinfra.com/v3/openai")
PPIO_MODEL_NAME = os.getenv("PPIO_MODEL_NAME", "qwen/qwen3.5-397b-a17b")

QWEATHER_KEY = os.getenv("QWEATHER_KEY")
AMAP_KEY = os.getenv("AMAP_KEY")

if not all([PPIO_API_KEY, QWEATHER_KEY, AMAP_KEY]):
    print("❌ 错误：请检查 .env 文件")
    sys.exit(1)

print(f"✅ 正在连接到 PPIO 模型: {PPIO_MODEL_NAME} ...")

llm = ChatOpenAI(
    model=PPIO_MODEL_NAME,
    api_key=PPIO_API_KEY,
    base_url=PPIO_BASE_URL,
    temperature=0
)

# ==========================================
# 1. L1 层：真实 API 接入 (最终稳定版)
# ==========================================

@tool
def get_real_weather(location: str) -> str:
    """
    查询指定城市的实时天气。
    参数 location: 城市名称，例如 '北京', '上海'
    """
    print(f"🔧 [L1] 正在连接和风天气 API 查询 {location}...")
    
    # 第一步：先获取城市 ID
    city_url = f"https://devapi.qweather.com/v2/city/lookup?location={location}&key={QWEATHER_KEY}"
    try:
        # 1. 查城市 ID
        city_resp = requests.get(city_url, timeout=5).json()
        
        if city_resp['code'] != '200':
            return f"天气查询失败：找不到城市 {location}"
            
        city_id = city_resp['location'][0]['id']
        
        # 2. 用 ID 查天气
        weather_url = f"https://devapi.qweather.com/v7/weather/now?location={city_id}&key={QWEATHER_KEY}"
        weather_resp = requests.get(weather_url, timeout=5)
        
        # 特殊处理：如果返回的内容是空的，说明触发了频率限制
        if not weather_resp.text:
             return "天气查询失败：API 请求过于频繁（触发频率限制），请稍后再试。"

        data = weather_resp.json()
        
        if data['code'] == '200':
            now = data['now']
            return f"城市：{location}，天气：{now['text']}，温度：{now['temp']}°C，风向：{now['windDir']}，风力：{now['windScale']}级。"
        else:
            return f"天气数据获取失败：{data.get('msg', '未知错误')}"
            
    except Exception as e:
        return f"天气查询接口出错：{str(e)}"

@tool
def get_real_traffic(origin: str, destination: str) -> str:
    """
    查询从出发地到目的地的驾车耗时。
    """
    # 修复：使用更标准的行政区划地名 "北京市朝阳区政府"，确保高德能识别
    if "SUB-101" in destination or "变电站" in destination:
        destination = "北京市朝阳区政府"
        print(f"🔧 [L1] 自动修正目的地为具体地标: {destination}")

    print(f"🔧 [L1] 正在连接高德地图 API 规划路线...")
    
    url = "https://restapi.amap.com/v3/direction/driving"
    params = {
        "key": AMAP_KEY,
        "origin": origin,
        "destination": destination,
        "strategy": 0
    }
    
    try:
        response = requests.get(url, params=params, timeout=5)
        data = response.json()
        
        if data['status'] == '1' and data['info'] == 'OK':
            if data.get('route') and data['route'].get('paths'):
                path = data['route']['paths'][0]
                distance = int(path['distance']) / 1000 
                duration = int(path['duration']) / 60  
                
                traffic_status = "畅通"
                if duration > 60: traffic_status = "拥堵"
                
                return f"路线：{origin} 到 {destination}。距离：{distance:.1f}公里，预计耗时：{duration:.0f}分钟。路况：{traffic_status}。"
            else:
                return "无法规划路线，请检查地点名称。"
        else:
            return f"高德API错误：{data.get('info', '未知错误')}"
            
    except Exception as e:
        return f"交通查询接口出错：{str(e)}"

@tool
def get_substation_sensor(sub_id: str) -> str:
    """查询变电站传感器的实时数据"""
    print(f"🔧 [L1] 正在查询内部传感器接口: {sub_id}...")
    if "101" in sub_id:
        return "告警！检测到变压器温度过高 (95°C)，且电流波动剧烈。"
    return "设备运行正常。"

tools = [get_real_weather, get_real_traffic, get_substation_sensor]
llm_with_tools = llm.bind_tools(tools)

# ==========================================
# 2. L2 层：Agent 逻辑
# ==========================================

def run_agent(user_input: str):
    print(f"\n\n👤 用户输入: {user_input}")
    print("-" * 30)

    messages = [HumanMessage(content=user_input)]

    ai_msg = llm_with_tools.invoke(messages)
    messages.append(ai_msg)

    if ai_msg.tool_calls:
        print(f"🧠 AI 思考: 我需要调用工具。")
        
        for tool_call in ai_msg.tool_calls:
            target_tool = None
            for t in tools:
                if t.name == tool_call["name"].lower():
                    target_tool = t
                    break
            
            if target_tool:
                print(f"🛠️  AI 决定调用: {tool_call['name']}")
                print(f"📝 参数: {tool_call['args']}")

                tool_output = target_tool.invoke(tool_call["args"])
                
                tool_msg = ToolMessage(content=str(tool_output), tool_call_id=tool_call["id"])
                print(f"✅ 真实数据返回: {tool_output}")
                messages.append(tool_msg)

        print("🤖 正在生成最终报告...")
        final_response = llm_with_tools.invoke(messages)
        print(f"\n💡 最终回复:\n{final_response.content}")
    else:
        print(f"\n💡 最终回复:\n{ai_msg.content}")

# ==========================================
# 3. 运行测试
# ==========================================

if __name__ == "__main__":
    run_agent("我是抢修队，现在在**北京站**。变电站 **SUB-101** 报警了，请帮我查一下故障详情，并告诉我现在的天气适不适合出去？去那里的路况怎么样？")