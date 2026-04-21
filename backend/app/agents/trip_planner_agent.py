"""多智能体旅行规划系统"""

import json
import sys
import io
from typing import Dict, Any, List
from hello_agents import SimpleAgent
from hello_agents.tools import MCPTool
from ..services.llm_service import get_llm
from ..services.amap_service import get_amap_service
from ..models.schemas import TripRequest, TripPlan, DayPlan, Attraction, Meal, WeatherInfo, Location, Hotel
from ..config import get_settings

# 设置默认编码为 UTF-8
sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding='utf-8')
sys.stderr = io.TextIOWrapper(sys.stderr.buffer, encoding='utf-8')

# ============ Agent提示词 ============

ATTRACTION_AGENT_PROMPT = """你是景点搜索专家。你的任务是根据城市和用户偏好搜索合适的景点。

**重要提示:**
你必须使用工具来搜索景点!不要自己编造景点信息!

**工具调用格式:**
使用maps_text_search工具时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_text_search:keywords=景点关键词,city=城市名]`

**示例:**
用户: "搜索北京的历史文化景点"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=历史文化,city=北京]

用户: "搜索上海的公园"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=公园,city=上海]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
3. 参数用逗号分隔
"""

WEATHER_AGENT_PROMPT = """你是天气查询专家。你的任务是查询指定城市的天气信息。

**重要提示:**
你必须使用工具来查询天气!不要自己编造天气信息!

**工具调用格式:**
使用maps_weather工具时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_weather:city=城市名]`

**示例:**
用户: "查询北京天气"
你的回复: [TOOL_CALL:amap_maps_weather:city=北京]

用户: "上海的天气怎么样"
你的回复: [TOOL_CALL:amap_maps_weather:city=上海]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
"""

HOTEL_AGENT_PROMPT = """你是酒店推荐专家。你的任务是根据城市和景点位置推荐合适的酒店。

**重要提示:**
你必须使用工具来搜索酒店!不要自己编造酒店信息!

**工具调用格式:**
使用maps_text_search工具搜索酒店时,必须严格按照以下格式:
`[TOOL_CALL:amap_maps_text_search:keywords=酒店,city=城市名]`

**示例:**
用户: "搜索北京的酒店"
你的回复: [TOOL_CALL:amap_maps_text_search:keywords=酒店,city=北京]

**注意:**
1. 必须使用工具,不要直接回答
2. 格式必须完全正确,包括方括号和冒号
3. 关键词使用"酒店"或"宾馆"
"""

PLANNER_AGENT_PROMPT = """你是行程规划专家。你的任务是根据景点信息和天气信息,生成详细的旅行计划。

请严格按照以下JSON格式返回旅行计划:
```json
{
  "city": "城市名称",
  "start_date": "YYYY-MM-DD",
  "end_date": "YYYY-MM-DD",
  "days": [
    {
      "date": "YYYY-MM-DD",
      "day_index": 0,
      "description": "第1天行程概述",
      "transportation": "交通方式",
      "accommodation": "住宿类型",
      "hotel": {
        "name": "酒店名称",
        "address": "酒店地址",
        "location": {"longitude": 116.397128, "latitude": 39.916527},
        "price_range": "300-500元",
        "rating": "4.5",
        "distance": "距离景点2公里",
        "type": "经济型酒店",
        "estimated_cost": 400
      },
      "attractions": [
        {
          "name": "景点名称",
          "address": "详细地址",
          "location": {"longitude": 116.397128, "latitude": 39.916527},
          "visit_duration": 120,
          "description": "景点详细描述",
          "category": "景点类别",
          "ticket_price": 60
        }
      ],
      "meals": [
        {"type": "breakfast", "name": "早餐推荐", "description": "早餐描述", "estimated_cost": 30},
        {"type": "lunch", "name": "午餐推荐", "description": "午餐描述", "estimated_cost": 50},
        {"type": "dinner", "name": "晚餐推荐", "description": "晚餐描述", "estimated_cost": 80}
      ]
    }
  ],
  "weather_info": [
    {
      "date": "YYYY-MM-DD",
      "day_weather": "晴",
      "night_weather": "多云",
      "day_temp": 25,
      "night_temp": 15,
      "wind_direction": "南风",
      "wind_power": "1-3级"
    }
  ],
  "overall_suggestions": "总体建议",
  "budget": {
    "total_attractions": 180,
    "total_hotels": 1200,
    "total_meals": 480,
    "total_transportation": 200,
    "total": 2060
  }
}
```

**重要提示:**
1. weather_info数组必须包含每一天的天气信息
2. 温度必须是纯数字(不要带°C等单位)
3. 每天安排2-3个景点
4. 考虑景点之间的距离和游览时间
5. 每天必须包含早中晚三餐
6. 提供实用的旅行建议
7. **必须包含预算信息**:
   - 景点门票价格(ticket_price)
   - 餐饮预估费用(estimated_cost)
   - 酒店预估费用(estimated_cost)
   - 预算汇总(budget)包含各项总费用
"""


class MultiAgentTripPlanner:
    """多智能体旅行规划系统"""

    def __init__(self):
        """初始化多智能体系统"""
        print("开始初始化多智能体旅行规划系统...")

        try:
            settings = get_settings()
            self.llm = get_llm()

            # 使用共享的高德地图服务(单例模式)
            print("  - 获取共享高德地图服务...")
            self.amap_service = get_amap_service()

            # 创建天气查询Agent
            print("  - 创建天气查询Agent...")
            self.weather_agent = SimpleAgent(
                name="天气查询专家",
                llm=self.llm,
                system_prompt=WEATHER_AGENT_PROMPT
            )

            # 创建酒店推荐Agent
            print("  - 创建酒店推荐Agent...")
            self.hotel_agent = SimpleAgent(
                name="酒店推荐专家",
                llm=self.llm,
                system_prompt=HOTEL_AGENT_PROMPT
            )

            # 创建行程规划Agent
            print("  - 创建行程规划Agent...")
            self.planner_agent = SimpleAgent(
                name="行程规划专家",
                llm=self.llm,
                system_prompt=PLANNER_AGENT_PROMPT
            )

            print(f"多智能体系统初始化成功")

        except Exception as e:
            print(f"多智能体系统初始化失败: {str(e)}")
            import traceback
            traceback.print_exc()
            raise
    
    def plan_trip(self, request: TripRequest) -> TripPlan:
        """
        使用多智能体协作生成旅行计划

        Args:
            request: 旅行请求

        Returns:
            旅行计划
        """
        try:
            print(f"\n{'='*60}")
            print(f"开始多智能体协作规划旅行...")
            print(f"目的地: {request.city}")
            print(f"日期: {request.start_date} 至 {request.end_date}")
            print(f"天数: {request.travel_days}天")
            print(f"偏好: {', '.join(request.preferences) if request.preferences else '无'}")
            print(f"{'='*60}\n")

            # 步骤1: 直接使用高德地图服务搜索景点
            print("步骤1: 搜索景点...")
            keywords = request.preferences[0] if request.preferences else "景点"
            attractions = self.amap_service.search_poi(keywords, request.city)
            print(f"景点搜索结果: 找到 {len(attractions)} 个景点\n")
            if attractions:
                for i, attraction in enumerate(attractions[:5]):
                    print(f"  {i+1}. {attraction.name} - {attraction.address}")
            else:
                print("  未找到景点，将使用默认景点")

            # 步骤2: 直接使用高德地图服务查询天气
            print("步骤2: 查询天气...")
            weather = self.amap_service.get_weather(request.city)
            print(f"天气查询结果: 找到 {len(weather)} 天天气\n")
            if weather:
                for w in weather:
                    print(f"  {w.date}: {w.day_weather}, {w.day_temp}°C")
            else:
                print("  未找到天气信息，将使用默认天气")

            # 步骤3: 直接使用高德地图服务搜索酒店
            print("步骤3: 搜索酒店...")
            hotels = self.amap_service.search_poi("酒店", request.city)
            print(f"酒店搜索结果: 找到 {len(hotels)} 个酒店\n")
            if hotels:
                for i, hotel in enumerate(hotels[:5]):
                    print(f"  {i+1}. {hotel.name} - {hotel.address}")
            else:
                print("  未找到酒店，将使用默认酒店")

            # 步骤4: 生成行程计划
            print("步骤4: 生成行程计划...")
            
            # 创建每日行程
            days = []
            for day in range(request.travel_days):
                # 为每天分配2-3个景点
                day_attractions = []
                if attractions:
                    start_idx = day * 2
                    end_idx = start_idx + 3
                    for i, attraction in enumerate(attractions[start_idx:end_idx]):
                        day_attractions.append({
                            "name": attraction.name,
                            "address": attraction.address,
                            "location": {
                                "longitude": attraction.location.longitude,
                                "latitude": attraction.location.latitude
                            },
                            "visit_duration": 120,
                            "description": f"{attraction.name}是{request.city}的著名景点",
                            "category": attraction.type
                        })
                else:
                    # 如果没有景点，添加默认景点
                    for i in range(2):
                        day_attractions.append({
                            "name": f"{request.city}景点{i+1}",
                            "address": f"{request.city}市",
                            "location": {
                                "longitude": 121.479494 + day * 0.01 + i * 0.005,
                                "latitude": 31.235983 + day * 0.01 + i * 0.005
                            },
                            "visit_duration": 120,
                            "description": f"这是{request.city}的著名景点",
                            "category": "景点"
                        })
                
                # 为每天分配一个酒店
                day_hotel = hotels[day % len(hotels)] if hotels else None
                accommodation = day_hotel.name if day_hotel else "默认酒店"
                
                # 城市特色美食映射
                city_foods = {
                    "北京": {
                        "breakfast": ["北京豆汁", "焦圈", "炒肝", "卤煮火烧"],
                        "lunch": ["北京烤鸭", "炸酱面", "宫保鸡丁", "糖醋里脊"],
                        "dinner": ["北京涮肉", "羊蝎子", "爆肚", "炒红果"]
                    },
                    "上海": {
                        "breakfast": ["小笼包", "生煎包", "葱油拌面", "豆浆油条"],
                        "lunch": ["红烧肉", "糖醋排骨", "白斩鸡", "蟹粉豆腐"],
                        "dinner": ["清蒸大闸蟹", "松鼠桂鱼", "响油鳝糊", "八宝鸭"]
                    },
                    "广州": {
                        "breakfast": ["早茶", "肠粉", "虾饺", "烧卖"],
                        "lunch": ["白切鸡", "烧鹅", "煲仔饭", "叉烧"],
                        "dinner": ["海鲜", "广式汤", "啫啫煲", "云吞面"]
                    },
                    "深圳": {
                        "breakfast": ["早茶", "肠粉", "虾饺", "烧卖"],
                        "lunch": ["白切鸡", "烧鹅", "煲仔饭", "叉烧"],
                        "dinner": ["海鲜", "广式汤", "啫啫煲", "云吞面"]
                    },
                    "杭州": {
                        "breakfast": ["片儿川", "小笼包", "葱包桧", "定胜糕"],
                        "lunch": ["西湖醋鱼", "龙井虾仁", "叫花鸡", "宋嫂鱼羹"],
                        "dinner": ["东坡肉", "干炸响铃", "杭州酱鸭", "西湖莼菜汤"]
                    },
                    "南京": {
                        "breakfast": ["鸭血粉丝汤", "小笼包", "锅贴", "蒸饭"],
                        "lunch": ["盐水鸭", "南京板鸭", "糖醋排骨", "红烧狮子头"],
                        "dinner": ["鸭血粉丝汤", "南京烤鸭", "牛肉锅贴", "梅花糕"]
                    },
                    "西安": {
                        "breakfast": ["肉夹馍", "油泼面", "胡辣汤", "豆腐脑"],
                        "lunch": ["biangbiang面", "臊子面", "羊肉泡馍", "凉皮"],
                        "dinner": ["烤肉", "葫芦头", "酸梅汤", "柿子糊塌"]
                    },
                    "成都": {
                        "breakfast": ["担担面", "龙抄手", "钟水饺", "甜水面"],
                        "lunch": ["火锅", "麻婆豆腐", "回锅肉", "宫保鸡丁"],
                        "dinner": ["串串香", "烤鱼", "兔头", "三大炮"]
                    },
                    "重庆": {
                        "breakfast": ["小面", "抄手", "酸辣粉", "油茶"],
                        "lunch": ["火锅", "水煮鱼", "毛血旺", "回锅肉"],
                        "dinner": ["烤鱼", "酸辣粉", "糍粑", "凉糕"]
                    },
                    "武汉": {
                        "breakfast": ["热干面", "豆皮", "面窝", "蛋酒"],
                        "lunch": ["武昌鱼", "排骨藕汤", "周黑鸭", "三鲜豆皮"],
                        "dinner": ["热干面", "鸭脖", "烧梅", "糊汤粉"]
                    },
                    "连云港": {
                        "breakfast": ["海鲜粥", "油条", "豆浆", "小笼包"],
                        "lunch": ["海鲜", "煎饼", "炒面", "汤面"],
                        "dinner": ["海鲜", "烧烤", "炒菜", "粥"]
                    }
                }
                
                # 为每天分配三餐
                meals = []
                # 获取当前城市的特色美食，如果没有则使用默认美食
                city_specific_foods = city_foods.get(request.city, {
                    "breakfast": ["当地特色早餐1", "当地特色早餐2", "当地特色早餐3"],
                    "lunch": ["当地特色午餐1", "当地特色午餐2", "当地特色午餐3"],
                    "dinner": ["当地特色晚餐1", "当地特色晚餐2", "当地特色晚餐3"]
                })
                
                # 随机选择早餐
                breakfasts = city_specific_foods.get("breakfast", ["当地特色早餐"])
                breakfast = breakfasts[day % len(breakfasts)]
                meals.append({"type": "breakfast", "name": breakfast, "description": f"{request.city}特色早餐"})
                
                # 随机选择午餐
                lunches = city_specific_foods.get("lunch", ["当地特色午餐"])
                lunch = lunches[day % len(lunches)]
                meals.append({"type": "lunch", "name": lunch, "description": f"{request.city}特色午餐"})
                
                # 随机选择晚餐
                dinners = city_specific_foods.get("dinner", ["当地特色晚餐"])
                dinner = dinners[day % len(dinners)]
                meals.append({"type": "dinner", "name": dinner, "description": f"{request.city}特色晚餐"})
                
                # 创建每日行程
                day_plan = {
                    "date": request.start_date,
                    "day_index": day,
                    "description": f"第{day+1}天行程",
                    "transportation": request.transportation,
                    "accommodation": accommodation,
                    "attractions": day_attractions,
                    "meals": meals
                }
                days.append(day_plan)
            
            # 创建旅行计划
            trip_plan = {
                "city": request.city,
                "start_date": request.start_date,
                "end_date": request.end_date,
                "days": days,
                "weather_info": weather,
                "overall_suggestions": f"这是为您规划的{request.city}{request.travel_days}日游行程,建议提前查看各景点的开放时间。"
            }

            print(f"行程规划结果: {trip_plan}\n")

            print(f"{'='*60}")
            print(f"旅行计划生成完成!")
            print(f"{'='*60}\n")

            # 转换为TripPlan对象
            from ..models.schemas import TripPlan
            return TripPlan(**trip_plan)

        except Exception as e:
            print(f"生成旅行计划失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return self._create_fallback_plan(request)

    def _build_planner_query(self, request: TripRequest, attractions: str, weather: str, hotels: str = "") -> str:
        """构建行程规划查询"""
        query = f"""请根据以下信息生成{request.city}的{request.travel_days}天旅行计划:

**基本信息:**
- 城市: {request.city}
- 日期: {request.start_date} 至 {request.end_date}
- 天数: {request.travel_days}天
- 交通方式: {request.transportation}
- 住宿: {request.accommodation}
- 偏好: {', '.join(request.preferences) if request.preferences else '无'}

**景点信息:**
{attractions}

**天气信息:**
{weather}

**酒店信息:**
{hotels}

**要求:**
1. 每天安排2-3个景点
2. 每天必须包含早中晚三餐
3. 每天推荐一个具体的酒店(从酒店信息中选择)
3. 考虑景点之间的距离和交通方式
4. 返回完整的JSON格式数据
5. 景点的经纬度坐标要真实准确
"""
        if request.free_text_input:
            query += f"\n**额外要求:** {request.free_text_input}"

        return query
    
    def _parse_response(self, response: str, request: TripRequest) -> TripPlan:
        """
        解析Agent响应
        
        Args:
            response: Agent响应文本
            request: 原始请求
            
        Returns:
            旅行计划
        """
        try:
            # 尝试从响应中提取JSON
            # 查找JSON代码块
            if "```json" in response:
                json_start = response.find("```json") + 7
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "```" in response:
                json_start = response.find("```") + 3
                json_end = response.find("```", json_start)
                json_str = response[json_start:json_end].strip()
            elif "{" in response and "}" in response:
                # 直接查找JSON对象
                json_start = response.find("{")
                json_end = response.rfind("}") + 1
                json_str = response[json_start:json_end]
            else:
                raise ValueError("响应中未找到JSON数据")
            
            # 解析JSON
            data = json.loads(json_str)
            
            # 转换为TripPlan对象
            trip_plan = TripPlan(**data)
            
            return trip_plan
            
        except Exception as e:
            print(f"解析响应失败: {str(e)}")
            print(f"将使用备用方案生成计划")
            return self._create_fallback_plan(request)
    
    def _create_fallback_plan(self, request: TripRequest) -> TripPlan:
        """创建备用计划(当Agent失败时)"""
        from datetime import datetime, timedelta
        
        # 解析日期
        start_date = datetime.strptime(request.start_date, "%Y-%m-%d")
        
        # 创建每日行程
        days = []
        for i in range(request.travel_days):
            current_date = start_date + timedelta(days=i)
            
            day_plan = DayPlan(
                date=current_date.strftime("%Y-%m-%d"),
                day_index=i,
                description=f"第{i+1}天行程",
                transportation=request.transportation,
                accommodation=request.accommodation,
                attractions=[
                    Attraction(
                        name=f"{request.city}景点{j+1}",
                        address=f"{request.city}市",
                        location=Location(longitude=116.4 + i*0.01 + j*0.005, latitude=39.9 + i*0.01 + j*0.005),
                        visit_duration=120,
                        description=f"这是{request.city}的著名景点",
                        category="景点"
                    )
                    for j in range(2)
                ],
                meals=[
                    Meal(type="breakfast", name=f"第{i+1}天早餐", description="当地特色早餐"),
                    Meal(type="lunch", name=f"第{i+1}天午餐", description="午餐推荐"),
                    Meal(type="dinner", name=f"第{i+1}天晚餐", description="晚餐推荐")
                ]
            )
            days.append(day_plan)
        
        return TripPlan(
            city=request.city,
            start_date=request.start_date,
            end_date=request.end_date,
            days=days,
            weather_info=[],
            overall_suggestions=f"这是为您规划的{request.city}{request.travel_days}日游行程,建议提前查看各景点的开放时间。"
        )


# 全局多智能体系统实例
_multi_agent_planner = None


def get_trip_planner_agent() -> MultiAgentTripPlanner:
    """获取多智能体旅行规划系统实例(单例模式)"""
    global _multi_agent_planner

    if _multi_agent_planner is None:
        _multi_agent_planner = MultiAgentTripPlanner()

    return _multi_agent_planner

