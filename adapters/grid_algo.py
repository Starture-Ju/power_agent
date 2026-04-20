# adapters/grid_algo.py
from typing import Any

import os
import requests
from dotenv import load_dotenv

load_dotenv()
class RiskAPIClient:
    """集成用户提供的外部风险 API 客户端"""
    def __init__(self):
        self.base_url = os.getenv("RISK_API_BASE_URL", "http://127.0.0.1:8000")
        self.api_prefix = "/py"

    def _url(self, path: str) -> str:
        return f"{self.base_url}{self.api_prefix}{path}"

    def get_latest_task_id(self) -> Any | None:
        """获取最新的任务 ID"""
        try:
            res = requests.get(self._url('/get/task/data'), timeout=5).json()
            # 假设返回列表，取第一个任务的 ID
            if res and len(res) > 0:
                return res[0].get("id")
            return None
        except Exception:
            return None

    def run_typhoon_risk(self, basic_data_id: int):
        """运行台风风险评估"""
        payload = {
            "AcModelType": "台风模型线路故障概率",
            "BasicDataId": basic_data_id,
            "boolRestart": False
        }
        return requests.post(self._url('/system/measurement/windMeasurementAlgorithm'), json=payload).json()

# 实例化客户端
risk_client = RiskAPIClient()

def get_risk_assessment() -> dict:
    """
    修改后的风险感知 API：调用真实外部接口
    """
    # 1. 尝试获取最新的基础数据 ID
    task_id = risk_client.get_latest_task_id()

    if not task_id:
        return {
            "status": "error",
            "data": "无法获取有效的任务 ID，请检查外部风险服务状态"
        }

    # 2. 调用真实的台风风险算法
    try:
        real_result = risk_client.run_typhoon_risk(task_id)
        return {
            "status": "success",
            "data": {
                "task_id": task_id,
                "overall_grid_risk": "评估完成",
                "detail": real_result, # 这里包含算法返回的具体概率
                "primary_risk_factor": "台风模型线路故障评估"
            }
        }
    except Exception as e:
        return {"status": "error", "data": f"调用风险算法失败: {str(e)}"}

def get_sensor_alarm(substation_id: str) -> dict:
    """内部感知：变电站传感器告警数据"""
    return {
        "status": "success",
        "data": {
            "substation_id": substation_id,
            "alert_level": "CRITICAL",
            "description": "检测到变压器温度过高 (95°C)，且电流波动剧烈",
            "timestamp": "2026-04-11T15:00:00"
        }
    }

def run_topology_identification(substation_id: str) -> dict:
    """自有算法：拓扑辨识API"""
    return {
        "status": "success",
        "data": {
            "algorithm": "Topology_ID_v1",
            "target": substation_id,
            "disconnected_nodes": ["Node-A2", "Node-B4"],
            "network_integrity": 85.5
        }
    }

def run_fault_location(substation_id: str) -> dict:
    """自有算法：故障预测和故障定位API"""
    return {
        "status": "success",
        "data": {
            "algorithm": "Fault_Locate_v2",
            "target": substation_id,
            "predicted_fault_point": "Transformer_T1_Primary_Coil",
            "confidence_score": 0.92
        }
    }

def get_risk_assessment() -> dict:
    """自有算法：风险感知API"""
    return {
         "status": "success",
         "data": {
             "overall_grid_risk": "HIGH",
             "primary_risk_factor": "Weather + Equipment Failure Cascade"
         }
    }

def generate_dispatch_plan() -> dict:
    """自有算法：调度方案API"""
    return {
        "status": "success",
        "data": {
            "plan_id": "DP-20260411-001",
            "actions": [
                "1. 隔离故障节点 Node-A2, Node-B4",
                "2. 派遣应急抢修车至变电站",
                "3. 切换备用线路供电"
            ]
        }
    }