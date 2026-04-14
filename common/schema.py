# power_agent/common/schema.py
from pydantic import BaseModel, Field
from typing import Any, Optional, Dict
from datetime import datetime

class StandardResponse(BaseModel):
    """
    这是所有接口必须遵守的“标准信封”格式。
    无论底层数据怎么变，Agent 永远看到的是这个结构。
    """
    status: str = Field(..., description="请求状态：success 或 error")
    code: int = Field(200, description="业务状态码，200表示正常")
    message: str = Field("", description="附加说明信息，比如错误原因")
    data: Optional[Any] = Field(None, description="真正的业务数据，放在这里")
    meta: Dict[str, Any] = Field(
        default_factory=lambda: {
            "source": "mock",
            "timestamp": datetime.now().isoformat()
        },
        description="元数据：告诉Agent数据来源（真实/模拟）、时间戳等"
    )