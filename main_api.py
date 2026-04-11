# main_api.py
from fastapi import FastAPI
import uvicorn

# 导入你的适配器
from adapters.env_api import get_weather_data, get_traffic_data, get_renewable_energy_data
from adapters.grid_algo import (
    get_sensor_alarm, run_topology_identification, 
    run_fault_location, get_risk_assessment, generate_dispatch_plan
)

# 初始化 FastAPI 实例
app = FastAPI(
    title="Data Sensing Layer API", 
    description="智慧电网自主决策智能体 - L1 数据感知层统一接口网关",
    version="1.0"
)

# ==========================================
# 1. 外部环境 API
# ==========================================
@app.get("/api/v1/env/weather")
def api_weather(location: str):
    return get_weather_data(location)

@app.get("/api/v1/env/traffic")
def api_traffic(origin: str, destination: str):
    return get_traffic_data(origin, destination)

@app.get("/api/v1/env/renewable")
def api_renewable():
    return get_renewable_energy_data()

# ==========================================
# 2. 内部感知与算法 API
# ==========================================
@app.get("/api/v1/grid/sensor")
def api_sensor(substation_id: str):
    return get_sensor_alarm(substation_id)

@app.get("/api/v1/grid/topology")
def api_topology(substation_id: str):
    return run_topology_identification(substation_id)

@app.get("/api/v1/grid/fault-location")
def api_fault_location(substation_id: str):
    return run_fault_location(substation_id)

@app.get("/api/v1/grid/risk")
def api_risk():
    return get_risk_assessment()

@app.get("/api/v1/grid/dispatch-plan")
def api_dispatch_plan():
    return generate_dispatch_plan()

# 启动服务器
if __name__ == "__main__":
    print("🚀 正在启动 L1 数据感知层统一接口网关...")
    # host="0.0.0.0" 允许同局域网访问，方便未来演示
    uvicorn.run(app, host="127.0.0.1", port=8000)