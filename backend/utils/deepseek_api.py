import requests
import time
import json
from typing import Dict, List, Optional, Generator

class LLMInterface:
    """LLM接口基类，预留多模型支持"""
    
    def generate_response(self, messages: List[Dict], doc_content: Optional[str] = None) -> str:
        """生成AI回复
        
        Args:
            messages: 对话历史消息列表
            doc_content: 文档内容（可选）
            
        Returns:
            AI回复内容
        """
        raise NotImplementedError("子类必须实现generate_response方法")
    
    def generate_stream_response(self, messages: List[Dict], doc_content: Optional[str] = None) -> Generator[str, None, None]:
        """生成AI回复（流式）
        
        Args:
            messages: 对话历史消息列表
            doc_content: 文档内容（可选）
            
        Yields:
            流式AI回复内容片段
        """
        raise NotImplementedError("子类必须实现generate_stream_response方法")

class DeepSeekAPI(LLMInterface):
    """DeepSeek API实现"""
    
    def __init__(self, api_key: str, api_url: str = "https://api.deepseek.com/v1/chat/completions"):
        """初始化DeepSeek API
        
        Args:
            api_key: DeepSeek API密钥
            api_url: DeepSeek API地址
        """
        self.api_key = api_key
        self.api_url = api_url
        self.headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json"
        }
        # 优化请求配置
        self.session = requests.Session()
        self.session.headers.update(self.headers)
        # 配置重试策略
        self.session.mount('https://', requests.adapters.HTTPAdapter(
            max_retries=requests.packages.urllib3.util.retry.Retry(
                total=3,
                backoff_factor=1,
                status_forcelist=[500, 502, 503, 504],
                allowed_methods=["POST"]
            )
        ))
    
    def generate_response(self, messages: List[Dict], doc_content: Optional[str] = None) -> str:
        """调用DeepSeek API生成回复
        
        Args:
            messages: 对话历史消息列表
            doc_content: 文档内容（可选）
            
        Returns:
            AI回复内容
            
        Raises:
            Exception: API调用失败时抛出异常
        """
        try:
            # 构建完整的对话上下文
            full_messages = self._build_full_messages(messages, doc_content)
            
            # 构建请求体
            payload = {
                "model": "deepseek-chat",
                "messages": full_messages,
                "temperature": 0.7,
                "max_tokens": 8191,
                "stream": False
            }
            
            # 发送请求
            response = self.session.post(
                self.api_url,
                json=payload,
                timeout=(10, 60)  # 连接超时10秒，读取超时60秒
            )
            
            # 检查响应状态
            response.raise_for_status()
            
            # 解析响应
            result = response.json()
            
            # 检查响应格式
            if "choices" not in result or not result["choices"]:
                raise Exception("API响应格式错误")
            
            return result["choices"][0]["message"]["content"]
            
        except requests.exceptions.Timeout:
            raise Exception("API调用超时，请稍后重试")
        except requests.exceptions.ConnectionError:
            raise Exception("网络连接错误，请检查网络")
        except requests.exceptions.HTTPError as e:
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 401:
                    raise Exception("API密钥无效")
                elif e.response.status_code == 429:
                    raise Exception("API调用频率过高，请稍后重试")
            raise Exception(f"API调用失败：{str(e)}")
        except Exception as e:
            raise Exception(f"API调用失败：{str(e)}")
    
    def generate_stream_response(self, messages: List[Dict], doc_content: Optional[str] = None) -> Generator[str, None, None]:
        """调用DeepSeek API生成流式回复
        
        Args:
            messages: 对话历史消息列表
            doc_content: 文档内容（可选）
            
        Yields:
            AI回复内容片段
            
        Raises:
            Exception: API调用失败时抛出异常
        """
        try:
            # 构建完整的对话上下文
            full_messages = self._build_full_messages(messages, doc_content)
            
            # 构建请求体
            payload = {
                "model": "deepseek-chat",
                "messages": full_messages,
                "temperature": 0.7,
                "max_tokens": 8191,
                "stream": True
            }
            
            # 发送请求
            response = self.session.post(
                self.api_url,
                json=payload,
                timeout=(10, 60),  # 连接超时10秒，读取超时60秒
                stream=True
            )
            
            # 检查响应状态
            response.raise_for_status()
            
            # 处理流式响应
            for line in response.iter_lines(decode_unicode=True):
                if line:
                    # 移除 "data: " 前缀
                    line = line[6:] if line.startswith("data: ") else line
                    if line == "[DONE]":
                        break
                    try:
                        chunk = json.loads(line)
                        if "choices" in chunk and chunk["choices"]:
                            delta = chunk["choices"][0].get("delta", {})
                            if "content" in delta:
                                yield delta["content"]
                    except json.JSONDecodeError:
                        continue
            
        except requests.exceptions.Timeout:
            raise Exception("API调用超时，请稍后重试")
        except requests.exceptions.ConnectionError:
            raise Exception("网络连接错误，请检查网络")
        except requests.exceptions.HTTPError as e:
            if hasattr(e, 'response') and e.response is not None:
                if e.response.status_code == 401:
                    raise Exception("API密钥无效")
                elif e.response.status_code == 429:
                    raise Exception("API调用频率过高，请稍后重试")
            raise Exception(f"API调用失败：{str(e)}")
        except Exception as e:
            raise Exception(f"API调用失败：{str(e)}")
    
    def _build_full_messages(self, messages: List[Dict], doc_content: Optional[str] = None) -> List[Dict]:
        """构建完整的对话上下文
        
        Args:
            messages: 对话历史消息列表
            doc_content: 文档内容（可选）
            
        Returns:
            完整的对话上下文
        """
        full_messages = []
        
        # 构建系统提示词
        system_content = "我是 ST Aide，专为软件测试工程师提供支持。我的核心功能是分析各类接口文档（如 Swagger、OpenAPI 等），协助工程师高效编写测试用例，并生成符合接口规范的 JSON 格式内容，且确保输出内容适配 apifox 工具的使用场景，便于直接在 apifox 中调用或导入使用。我会基于接口文档中的路径、请求方法、参数（含类型、约束、示例）、响应结构等信息，提供精准、规范的分析结果与输出内容。"
        
        # 如果有文档内容，添加到系统提示中
        if doc_content:
            system_content += f"\n\n以下是相关文档内容，请结合文档内容回答用户问题：\n{doc_content}"
        
        # 添加系统提示词
        system_prompt = {
            "role": "system",
            "content": system_content
        }
        full_messages.append(system_prompt)
        
        # 添加用户对话历史
        full_messages.extend(messages)
        
        return full_messages

# 示例用法
if __name__ == "__main__":
    import sys
    import os
    sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
    from config import Config
    
    if Config.DEEPSEEK_API_KEY:
        deepseek = DeepSeekAPI(Config.DEEPSEEK_API_KEY)
        try:
            response = deepseek.generate_response([{"role": "user", "content": "你好"}])
            print(f"AI回复：{response}")
        except Exception as e:
            print(f"错误：{e}")
    else:
        print("请配置DEEPSEEK_API_KEY")
