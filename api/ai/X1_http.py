import json
import requests
import os


# 从文件加载API密钥
def load_api_key():
    # 使用相对于本文件的路径
    current_dir = os.path.dirname(os.path.abspath(__file__))
    # 从 api/ai/ 目录返回到项目根目录，然后进入 data/key/
    # api/ai/ -> api/ -> 项目根 -> data/key/
    key_dir = os.path.join(current_dir, '..', '..', 'data', 'key')
    key_dir = os.path.normpath(key_dir)
    key_file = os.path.join(key_dir, 'x1_api_key.txt')
    
    if os.path.exists(key_file):
        with open(key_file, 'r', encoding='utf-8') as f:
            key = f.read().strip()
            if key:
                # 检查是否已经是完整的Bearer格式
                if key.startswith('Bearer '):
                    return key
                # 检查是否是"API Key:Secret"格式
                elif ':' in key:
                    # 讯飞星火API格式：Bearer APIKey:Secret
                    return f"Bearer {key}"
                else:
                    # 添加Bearer前缀
                    return f"Bearer {key}"
    return None

api_key = load_api_key()

if api_key:
    print(f"使用X1 API密钥: {api_key[:20]}...{api_key[-10:]}")
else:
    print("警告: X1 API密钥未配置")

url = "https://spark-api-open.xf-yun.com/v2/chat/completions"

# 请求模型，并将结果输出
def get_answer(message):
    #初始化请求体
    headers = {
        'Authorization':api_key,
        'content-type': "application/json"
    }
    body = {
        "model": "x1",
        "user": "user_id",
        "messages": message,
        # 下面是可选参数
        "stream": True
    }
    full_response = ""  # 存储返回结果
    isFirstContent = True  # 首帧标识

    try:
        response = requests.post(url=url,json= body,headers= headers,stream= True)
        response.raise_for_status()  # 检查HTTP状态码
        
        # print(response)
        for chunks in response.iter_lines():
            # 打印返回的每帧内容
            # print(chunks)
            if (chunks and '[DONE]' not in str(chunks)):
                try:
                    # 确保chunks是字节类型
                    if isinstance(chunks, bytes):
                        chunks_str = chunks.decode('utf-8')
                    else:
                        chunks_str = str(chunks)
                    
                    # 检查是否以'data: '开头
                    if chunks_str.startswith('data: '):
                        data_org = chunks_str[6:]
                        if data_org.strip():
                            chunk = json.loads(data_org)
                            text = chunk['choices'][0]['delta']
                            # 判断思维链状态并输出
                            if ('reasoning_content' in text and '' != text['reasoning_content']):
                                reasoning_content = text["reasoning_content"]
                                print(reasoning_content, end="")
                            # 判断最终结果状态并输出
                            if ('content' in text and '' != text['content']):
                                content = text["content"]
                                if (True == isFirstContent):
                                    print("\n*******************以上为思维链内容，模型回复内容如下********************\n")
                                    isFirstContent = False
                                print(content, end="")
                                full_response += content
                except json.JSONDecodeError as e:
                    print(f"JSON解析错误: {e}")
                except Exception as e:
                    print(f"处理响应块失败: {e}")
    except Exception as e:
        print(f"API调用失败: {e}")
        # 返回明确的错误信息，而不是默认分析结果
        full_response = f"AI分析功能未启用: {str(e)}"
    return full_response


# 管理对话历史，按序编为列表
def getText(text,role, content):
    jsoncon = {}
    jsoncon["role"] = role
    jsoncon["content"] = content
    text.append(jsoncon)
    return text

# 获取对话中的所有角色的content长度
def getlength(text):
    length = 0
    for content in text:
        temp = content["content"]
        leng = len(temp)
        length += leng
    return length

# 判断长度是否超长，当前限制8K tokens
def checklen(text):
    while (getlength(text) > 11000):
        del text[0]
    return text


#主程序入口
if __name__ =='__main__':

    #对话历史存储列表
    chatHistory = []
    #循环对话轮次
    while (1):
        # 等待控制台输入
        Input = input("\n" + "我:")
        question = checklen(getText(chatHistory,"user", Input))
        # 开始输出模型内容
        print("星火:", end="")
        getText(chatHistory,"assistant", get_answer(question))


