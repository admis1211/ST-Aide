import requests
import os

def test_document_parsing(filename):
    print(f"\n测试解析文档：{filename}")
    url = "http://localhost:5000/api/parse-doc"
    
    # 首先上传文档，获取file_id
    upload_url = "http://localhost:5000/api/upload"
    files = {"file": open(filename, "rb")}
    upload_response = requests.post(upload_url, files=files)
    
    if upload_response.status_code == 200 and upload_response.json().get("success"):
        file_id = upload_response.json().get("file_id")
        print(f"文件上传成功，file_id：{file_id}")
        
        # 测试解析文档
        headers = {"Content-Type": "application/json"}
        data = {"file_id": file_id, "extract_type": "full"}
        parse_response = requests.post(url, json=data, headers=headers)
        
        print(f"解析状态码：{parse_response.status_code}")
        parse_data = parse_response.json()
        
        if parse_response.status_code == 200 and parse_data.get("success"):
            content = parse_data.get("content")
            print(f"解析成功，内容长度：{len(content)} 字符")
            print(f"解析内容预览：{content[:100]}...")
            
            # 检查是否包含数字（如果是包含数字的文档）
            if "with_numbers" in filename:
                has_numbers = any(char.isdigit() for char in content)
                print(f"文档应包含数字：{'✓ 包含' if has_numbers else '✗ 不包含'}")
            else:
                has_numbers = any(char.isdigit() for char in content)
                print(f"文档应不包含数字：{'✓ 不包含' if not has_numbers else '✗ 包含'}")
            
            return True
        else:
            print(f"✗ 文档解析失败：{parse_data}")
            return False
    else:
        print(f"✗ 文档上传失败，无法测试解析功能")
        return False

if __name__ == "__main__":
    # 测试解析不包含数字的文档
    test_document_parsing("test_no_numbers.docx")
    
    # 测试解析包含数字的文档
    test_document_parsing("test_with_numbers.docx")