import os
import sys
import requests
from typing import List, Dict, Any
from pypinyin import lazy_pinyin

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

if not PPIO_API_KEY:
    print("❌ 错误：请检查 .env 文件中的 PPIO_API_KEY")
    sys.exit(1)

# L1 网关统一入口地址
GATEWAY_URL = "http://127.0.0.1:8000/api/v1"

print(f"✅ 正在连接到 PPIO 模型: {PPIO_MODEL_NAME} ...")

llm = ChatOpenAI(
    model=PPIO_MODEL_NAME,
    api_key=PPIO_API_KEY,
    base_url=PPIO_BASE_URL,
    temperature=0
)

# ==========================================
# 1. 经过适配器封装的工具集 (连接 L1 网关)
# ==========================================

@tool
def get_weather(location: str) -> str:
    """查询指定城市的实时天气和气象预警。"""
    # 如果输入包含中文，则转换为拼音
    pinyin_location = "".join(lazy_pinyin(location))
    print(f"📡 [Agent -> L1] 请求天气数据: {location} (拼音: {pinyin_location})")
    try:
        response = requests.get(f"{GATEWAY_URL}/env/weather", params={"location": pinyin_location}, timeout=5)
        return str(response.json().get("data", "未获取到有效天气数据"))
    except Exception as e:
        return f"天气接口访问失败: {str(e)}"

@tool
def get_traffic(origin: str, destination: str) -> str:
    """查询出发地到目的地的驾车距离、耗时及实时路况。"""
    print(f"📡 [Agent -> L1] 请求交通数据: {origin} -> {destination}")
    try:
        response = requests.get(f"{GATEWAY_URL}/env/traffic", params={"origin": origin, "destination": destination}, timeout=5)
        return str(response.json().get("data", "未获取到有效路况数据"))
    except Exception as e:
        return f"交通接口访问失败: {str(e)}"

@tool
def get_substation_analysis(sub_id: str) -> str:
    """
    通过 L1 网关综合研判变电站状态。
    包含：传感器告警、拓扑辨识结果、故障定位预测。
    """
    print(f"📡 [Agent -> L1] 请求变电站综合研判: {sub_id}")
    try:
        # 并发/连续调用网关的多个算法接口
        sensor_data = requests.get(f"{GATEWAY_URL}/grid/sensor", params={"substation_id": sub_id}).json()
        topo_data = requests.get(f"{GATEWAY_URL}/grid/topology", params={"substation_id": sub_id}).json()
        fault_data = requests.get(f"{GATEWAY_URL}/grid/fault-location", params={"substation_id": sub_id}).json()
        
        combined_info = {
            "实时告警": sensor_data.get("data"),
            "拓扑状态": topo_data.get("data"),
            "精准定位": fault_data.get("data")
        }
        return str(combined_info)
    except Exception as e:
        return f"电力算法接口访问失败: {str(e)}"

@tool
def get_system_risk_and_plan() -> str:
    """获取当前全网的风险感知评估以及系统自动生成的初步调度方案。"""
    print(f"📡 [Agent -> L1] 请求全网风险评估与调度预案")
    try:
        risk_data = requests.get(f"{GATEWAY_URL}/grid/risk").json()
        plan_data = requests.get(f"{GATEWAY_URL}/grid/dispatch-plan").json()
        renewable_data = requests.get(f"{GATEWAY_URL}/env/renewable").json()

        combined_report = {
            "全网风险等级": risk_data.get("data"),
            "建议调度方案": plan_data.get("data"),
            "新能源出力参考": renewable_data.get("data")
        }
        return str(combined_report)
    except Exception as e:
        return f"系统决策接口访问失败: {str(e)}"

# 将工具注入 LLM
tools = [get_weather, get_traffic, get_substation_analysis, get_system_risk_and_plan]
llm_with_tools = llm.bind_tools(tools)

# ==========================================
# 2. L2 层：Agent 决策逻辑 (保持原有逻辑)
# ==========================================

def run_agent(user_input: str):
    print(f"\n\n👤 用户输入: {user_input}")
    print("-" * 30)

    messages = [HumanMessage(content=user_input)]

    # 第一次推理
    ai_msg = llm_with_tools.invoke(messages)
    messages.append(ai_msg)

    if ai_msg.tool_calls:
        print(f"🧠 AI 思考: 我需要调用网关获取 L1 层感知数据...")
        
        for tool_call in ai_msg.tool_calls:
            target_tool = None
            for t in tools:
                if t.name == tool_call["name"].lower():
                    target_tool = t
                    break
            
            if target_tool:
                print(f"🛠️  AI 决定调用: {tool_call['name']}")
                print(f"📝 参数: {tool_call['args']}")

                # 执行工具调用 (实际发起 HTTP 请求到 FastAPI)
                tool_output = target_tool.invoke(tool_call["args"])
                
                tool_msg = ToolMessage(content=str(tool_output), tool_call_id=tool_call["id"])
                print(f"✅ 网关返回数据预览: {str(tool_output)[:100]}...")
                messages.append(tool_msg)

        print("🤖 正在整合多源信息生成最终决策报告...")
        final_response = llm_with_tools.invoke(messages)
        print(f"\n💡 最终回复:\n{final_response.content}")
    else:
        print(f"\n💡 最终回复:\n{ai_msg.content}")

# ==========================================
# 3. 运行测试
# ==========================================

if __name__ == "__main__":
    # 测试指令：触发多工具链式调用
    test_query = (
        "我是抢修队，现在在北京站。变电站 SUB-101 报警了，"
        "请帮我查一下故障详情（包含拓扑和定位），并告诉我现在的天气和过去的路况。"
        "最后请给出系统评估的风险和调度建议。"
    )
    run_agent(test_query)