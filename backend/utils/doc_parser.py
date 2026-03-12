from docx import Document
from typing import Optional, List
import os

class DocParser:
    """Word文档解析器"""
    
    def __init__(self):
        """初始化文档解析器"""
        pass
    
    def parse_doc(self, file_path: str, extract_type: str = "full", paragraphs: Optional[List[int]] = None) -> str:
        """解析Word文档
        
        Args:
            file_path: 文档文件路径
            extract_type: 提取类型，"full"表示全文，"paragraphs"表示指定段落
            paragraphs: 指定段落索引列表（从0开始），仅当extract_type为"paragraphs"时有效
            
        Returns:
            解析后的文本内容
            
        Raises:
            Exception: 解析失败时抛出异常
        """
        try:
            # 检查文件是否存在
            if not os.path.exists(file_path):
                raise Exception("文件不存在")
            
            # 检查文件是否为Word文档
            if not (file_path.endswith('.doc') or file_path.endswith('.docx')):
                raise Exception("不支持的文件格式，仅支持.doc/.docx文件")
            
            # 打开文档
            doc = Document(file_path)
            
            # 提取文本
            if extract_type == "full":
                # 提取全文
                text = []
                for para in doc.paragraphs:
                    if para.text.strip():
                        text.append(para.text.strip())
                return "\n".join(text)
            
            elif extract_type == "paragraphs":
                # 提取指定段落
                if not paragraphs:
                    raise Exception("未指定要提取的段落")
                
                text = []
                for idx in paragraphs:
                    if 0 <= idx < len(doc.paragraphs):
                        para_text = doc.paragraphs[idx].text.strip()
                        if para_text:
                            text.append(para_text)
                return "\n".join(text)
            
            else:
                raise Exception(f"不支持的提取类型：{extract_type}")
                
        except Exception as e:
            # 处理各种异常
            if "Unreadable content" in str(e):
                raise Exception("文档损坏，无法解析")
            elif "Package not found" in str(e):
                raise Exception("文档格式错误，无法解析")
            else:
                raise Exception(f"文档解析失败：{str(e)}")
    
    def get_paragraph_count(self, file_path: str) -> int:
        """获取文档段落数量
        
        Args:
            file_path: 文档文件路径
            
        Returns:
            段落数量
            
        Raises:
            Exception: 获取失败时抛出异常
        """
        try:
            doc = Document(file_path)
            return len(doc.paragraphs)
        except Exception as e:
            raise Exception(f"获取段落数量失败：{str(e)}")

# 示例用法
if __name__ == "__main__":
    parser = DocParser()
    try:
        # 替换为实际的Word文档路径进行测试
        # content = parser.parse_doc("test.docx")
        # print(f"文档内容：{content}")
        pass
    except Exception as e:
        print(f"解析失败：{e}")
