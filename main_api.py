
from fastapi import FastAPI
import uvicorn

# 导入适配器函数
from adapters.env_api import get_weather_data, get_traffic_data
from adapters.grid_algo import (
    get_sensor_alarm, run_topology_identification, 
    run_fault_location, get_risk_assessment, generate_dispatch_plan, get_renewable_energy_data
)

# 👇 新增导入
from common.schema import StandardResponse

from adapters.grid_algo import login_to_grid_system, generate_dispatch_plan



app = FastAPI(
    title="Data Sensing Layer API", 
    description="智慧电网自主决策智能体 - L1 数据感知层统一接口网关",
    version="1.0"
)

# ==========================================
# 1. 外部环境 API
# ==========================================
@app.get("/api/v1/env/weather", response_model=StandardResponse)
def api_weather(location: str):
    raw = get_weather_data(location)
    print(raw)
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "env_api.get_weather_data"}
    )

@app.get("/api/v1/env/traffic", response_model=StandardResponse)
def api_traffic(origin: str, destination: str):
    raw = get_traffic_data(origin, destination)
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "env_api.get_traffic_data"}
    )

@app.get("/api/v1/env/renewable", response_model=StandardResponse)
def api_renewable():
    raw = get_renewable_energy_data()
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "env_api.get_renewable_energy_data"}
    )

# ==========================================
# 2. 内部感知与算法 API
# ==========================================
@app.get("/api/v1/grid/sensor", response_model=StandardResponse)
def api_sensor():
    raw = get_sensor_alarm()
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "grid_algo.get_sensor_alarm"}
    )

@app.get("/api/v1/grid/topology", response_model=StandardResponse)
def api_topology():
    raw = run_topology_identification()
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "grid_algo.run_topology_identification"}
    )

@app.get("/api/v1/grid/fault-location", response_model=StandardResponse)
def api_fault_location():
    raw = run_fault_location()
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "grid_algo.run_fault_location"}
    )

@app.get("/api/v1/grid/risk", response_model=StandardResponse)
def api_risk():
    raw = get_risk_assessment()
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "grid_algo.get_risk_assessment"}
    )

@app.get("/api/v1/grid/dispatch-plan", response_model=StandardResponse)
def api_dispatch_plan():
    raw = generate_dispatch_plan()
    return StandardResponse(
        status=raw.get("status", "error"),
        code=200,
        message="",
        data=raw.get("data"),
        meta={"source": "mock", "adapter": "grid_algo.generate_dispatch_plan"}
    )

if __name__ == "__main__":
    # 1. 系统启动时，输入你 auth_user 表里有效的 Django 账号密码
    is_logged_in = login_to_grid_system("Starture", "DianAIDigital2026")
    if is_logged_in:
        print("🚀 正在启动 L1 数据感知层统一接口网关...")
        uvicorn.run(app, host="127.0.0.1", port=8000)
    else:
        print("login failed")