# adapters/grid_algo.py
import os
import requests
from dotenv import load_dotenv

load_dotenv()

# 全局变量，用于存储登录成功后获取的 JWT Token
_JWT_TOKEN = None

# ==========================================
# 身份认证模块
# ==========================================
def login_to_grid_system(username: str, password: str) -> bool:
    """
    请求 C++ 后端的 /api/login 接口，换取 JWT Token
    """
    global _JWT_TOKEN
    try:
        base_url = os.getenv("API_BASE_URL", "http://localhost:8001").rstrip("/")
        url = f"{base_url}/api/login"

        payload = {"username": username, "password": password}
        response = requests.post(url, json=payload)
        result = response.json()

        if result.get("code") == 200:
            _JWT_TOKEN = result.get("data", {}).get("token")
            return True
        else:
            return False
    except Exception:
        return False

# ==========================================
# 统一的辅助函数 (符合外层调用格式)
# ==========================================
def _fetch_real_data(router: str, glossary: dict) -> dict:
    """
    统一请求包装。
    返回格式必须为: {"status": "success"/"error", "data": Any}
    """
    global _JWT_TOKEN
    try:
        base_url = os.getenv("API_BASE_URL", "http://localhost:8001").rstrip("/")
        url = base_url + router

        headers = {"Content-Type": "application/json"}
        if _JWT_TOKEN:
            headers["Authorization"] = f"Bearer {_JWT_TOKEN}"
        else:
            return {"status": "error", "data": "Authorization failed: 尚未登录"}

        response = requests.get(url, headers=headers)
        real_result = response.json()

        if real_result.get("code") == 200:
            actual_data = real_result.get("data")
            # 将字段解释说明合并到 data 中，方便 AI Agent 直接阅读
            enhanced_data = {
                "values": actual_data,
                "_field_descriptions": glossary  # 注入语义化信息
            }
            return {"status": "success", "data": enhanced_data}
        else:
            error_msg = real_result.get("message", "后端业务错误")
            return {"status": "error", "data": error_msg}

    except Exception as e:
        return {"status": "error", "data": f"请求异常: {str(e)}"}

# ==========================================
# AI Agent 调用的接口函数
# ==========================================

def get_risk_assessment() -> dict:
    """
    获取全网及各线路的天气风险评估数据。
    返回字段包含: overall_risk_level(宏观风险), risk_probability(致灾概率), weather_context(气象背景)
    """
    glossary = {
        "overall_risk_level": "全网宏观安全预警评级 (High/Medium/Low)",
        "max_risk_probability": "全网最高故障概率极值",
        "risk_probability": "单条线路的复合倒杆断线概率",
        "average_wind_speed_m_s": "本地平均风速 (m/s)"
    }
    return _fetch_real_data("/api/RiskPrecept", glossary)


def get_sensor_alarm() -> dict:
    """
    获取变压器传感器/节点基础实时数据。
    关键字段: P_L(有功负荷), Q_L(无功负荷), VMAX/VMIN(电压上下限), CONTROL(1可控/0刚性)
    """
    glossary = {
        "NODE": "节点ID",
        "P_L": "有功负荷 (MW/标幺值)",
        "Q_L": "无功负荷 (MVar/标幺值)",
        "VMAX": "电压上限标幺值 (防止过压)",
        "VMIN": "电压下限标幺值 (防止欠压)",
        "WEIGHT": "保电优先级权重",
        "CONTROL": "是否为柔性可控负荷 (1:是, 0:否)"
    }
    return _fetch_real_data("/api/sensor", glossary)


def run_topology_identification() -> dict:
    """
    运行拓扑辨识，获取网架支路参数。
    包含: R(电阻), X(感抗), length(地理长度)
    """
    glossary = {
        "BRANCH": "支路ID",
        "FBUS": "起始节点 (From)",
        "TBUS": "终止节点 (To)",
        "R": "等效交流电阻 (标幺值)",
        "X": "等效感抗 (标幺值)",
        "length": "线路实际长度 (km)"
    }
    return _fetch_real_data("/api/topoIdt", glossary)


def run_fault_location() -> dict:
    """
    获取 AI 故障预测数据。
    包含: fault_probability(AI推理出的故障概率), DL(电流), WD(温度), SD(湿度)
    """
    glossary = {
        "DL": "实时电流负荷 (A)",
        "WD": "环境温度 (℃)",
        "SD": "相对湿度 (%)",
        "fault_probability": "AI推理计算出的短期内停电故障概率 (0-1)"
    }
    return _fetch_real_data("/api/faultPredict", glossary)


def generate_dispatch_plan() -> dict:
    """
    生成应急调度方案。
    包含: load_shedding(切负荷总量-越小越好), line_states(线路开关状态), node_states(节点复电状态)
    """

    glossary = {
        "load_shedding": "为了电网稳定被迫切除的总有功负荷量",
        "status (in line_states)": "开关动作策略 (1:闭合, 0:断开)",
        "status (in node_states)": "节点存活状态 (1:恢复供电, 0:失电)"
    }
    return _fetch_real_data("/api/dispatch", glossary)


def get_renewable_energy_data() -> dict:
    """
    获取新能源接入数据（风、光、储）。
    包含: UB(最大功率上界), SOC(储能电量), CDE(效率)
    """
    glossary = {
        "LABEL": "类型 (WT:风电, ESS:储能, PV:光伏)",
        "UB": "装机容量上限",
        "SOC_MIN/MAX": "储能安全荷电状态上下限",
        "CDE": "储能充放电转换效率"
    }
    return _fetch_real_data("/api/newEnergyData", glossary)