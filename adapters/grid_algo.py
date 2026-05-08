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
        # 如果 .env 没配 API_BASE_URL，默认用 8001 端口
        base_url = os.getenv("API_BASE_URL", "http://localhost:8001").rstrip("/")
        url = f"{base_url}/api/login"

        payload = {"username": username, "password": password}
        response = requests.post(url, json=payload)

        # 解析返回的 JSON
        result = response.json()

        if result.get("code") == 200:
            # 登录成功，保存 Token
            _JWT_TOKEN = result.get("data", {}).get("token")
            print(f"[Auth] 登录成功! 当前用户: {result.get('data', {}).get('username')}")
            return True
        else:
            print(f"[Auth] 登录失败: {result.get('error', '未知错误')}")
            return False

    except Exception as e:
        print(f"[Auth] 请求登录接口发生异常: {str(e)}")
        return False


# ==========================================
# 统一的辅助函数 (带 JWT 鉴权)
# ==========================================
def _fetch_real_data(router: str) -> dict:
    global _JWT_TOKEN
    try:
        base_url = os.getenv("API_BASE_URL", "http://localhost:8001").rstrip("/")
        url = base_url + router

        # 组装请求头，带上通行证
        headers = {"Content-Type": "application/json"}
        if _JWT_TOKEN:
            headers["Authorization"] = f"Bearer {_JWT_TOKEN}"
        else:
            print("[Warning] 尚未登录，请求会被后端拦截，请先调用 login_to_grid_system()")
            return {"status": "error", "data": "Authorization failed"}

        # 发起带 headers 的 GET 请求
        response = requests.get(url, headers=headers)

        # 将 Response 对象解析为 Python 字典
        real_result = response.json()

        # 检查后端的 HTTP 或业务拦截报错 (例如 code 401 认证失败, 500 服务器错误)
        if isinstance(real_result, dict):
            if real_result.get("code") in [401, 403]:
                return {"status": "error", "data": f"鉴权失败，请检查账号或重新登录: {real_result.get('error')}"}
            elif real_result.get("code") != 200:
                return {"status": "error", "data": real_result.get("error", "未知错误")}

        # 成功拿到数据，提取核心 data
        response_data = real_result.get("data", real_result)


        return {"status": "success", "data": response_data}

    except ValueError:
        return {"status": "error", "data": "后端返回的数据不是合法的 JSON 格式"}
    except Exception as e:
        return {"status": "error", "data": str(e)}


# ==========================================
# AI Agent 调用的接口函数
# ==========================================

def get_risk_assessment() -> dict:
    return _fetch_real_data("/api/RiskPrecept")


def get_sensor_alarm() -> dict:
    # 以后如果有需要，可以把 substation_id 拼接到 url 里: f"/api/sensor?id={substation_id}"
    return _fetch_real_data("/api/sensor")


def run_topology_identification() -> dict:
    return _fetch_real_data("/api/topoIdt")


def run_fault_location() -> dict:
    return _fetch_real_data("/api/faultPredict")


def generate_dispatch_plan() -> dict:
    return _fetch_real_data("/api/dispatch")


def get_renewable_energy_data() -> dict:
    return _fetch_real_data("/api/newEnergyData")