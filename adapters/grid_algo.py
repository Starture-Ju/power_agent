# adapters/grid_algo.py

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