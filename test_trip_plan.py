import requests
import json

# 测试旅行计划生成API
url = "http://localhost:8000/api/trip/plan"
headers = {"Content-Type": "application/json"}
data = {
    "city": "连云港",
    "start_date": "2024-12-01",
    "end_date": "2024-12-03",
    "travel_days": 3,
    "preferences": ["景点"],
    "transportation": "地铁",
    "accommodation": "酒店",
    "free_text_input": ""
}

print("发送请求到旅行计划API...")
response = requests.post(url, headers=headers, data=json.dumps(data), timeout=30)
print(f"响应状态码: {response.status_code}")
print(f"响应内容: {response.text}")
