"""
MiniMax API 客户端
支持 MiniMax-M2.7 模型的对话功能
"""
import requests
import json
from typing import List, Dict, Optional


class MiniMaxClient:
    """MiniMax API 客户端"""

    def __init__(self, api_key: str, model: str = "MiniMax-M2.7"):
        self.api_key = api_key
        self.model = model
        self.base_url = "https://api.minimax.chat/v1"
        self.headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json"
        }

    def chat(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1024
    ) -> Dict[str, str]:
        """
        发送对话请求

        Args:
            messages: 对话消息列表，格式 [{"role": "user/assistant/system", "content": "..."}]
            temperature: 温度参数 (0-1)
            max_tokens: 最大生成 token 数

        Returns:
            包含 think 和 content 的字典
        """
        url = f"{self.base_url}/chat/completions"

        payload = {
            "model": self.model,
            "messages": messages,
            "temperature": temperature,
            "max_tokens": max_tokens
        }

        try:
            response = requests.post(
                url,
                headers=self.headers,
                json=payload,
                timeout=60
            )
            response.raise_for_status()
            result = response.json()

            if "choices" in result and len(result["choices"]) > 0:
                msg = result["choices"][0]["message"]
                return {
                    "think": msg.get("think", ""),
                    "content": msg.get("content", msg.get("text", ""))
                }
            else:
                return {"think": "", "content": "抱歉，未能获取到有效回复"}

        except requests.exceptions.RequestException as e:
            return {"think": "", "content": f"请求错误: {str(e)}"}
        except json.JSONDecodeError as e:
            return {"think": "", "content": f"响应解析错误: {str(e)}"}

    def simple_chat(self, user_input: str, system_prompt: str = "") -> str:
        """
        简单的单轮对话

        Args:
            user_input: 用户输入
            system_prompt: 系统提示词

        Returns:
            AI 回复
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": user_input})

        return self.chat(messages)


# 全局客户端实例
_client: Optional[MiniMaxClient] = None


def get_client() -> MiniMaxClient:
    """获取或创建 MiniMax 客户端实例"""
    global _client
    if _client is None:
        from config import MINIMAX_API_KEY, MINIMAX_MODEL
        _client = MiniMaxClient(
            api_key=MINIMAX_API_KEY,
            model=MINIMAX_MODEL
        )
    return _client
