"""高德地图服务封装"""

import httpx
from typing import List, Dict, Any, Optional
from ..config import get_settings
from ..models.schemas import Location, POIInfo, WeatherInfo


class AmapService:
    """高德地图服务封装类"""
    
    def __init__(self):
        """初始化服务"""
        self.settings = get_settings()
        print("AmapService初始化成功，使用直接API调用")
    
    def search_poi(self, keywords: str, city: str, citylimit: bool = True) -> List[POIInfo]:
        """
        搜索POI
        
        Args:
            keywords: 搜索关键词
            city: 城市
            citylimit: 是否限制在城市范围内
            
        Returns:
            POI信息列表
        """
        try:
            print(f"开始搜索POI: keywords={keywords}, city={city}")
            
            # 直接调用高德地图API
            url = "https://restapi.amap.com/v3/place/text"
            params = {
                "key": self.settings.amap_api_key,
                "keywords": keywords,
                "city": city,
                "citylimit": "true" if citylimit else "false",
                "offset": 20,
                "page": 1,
                "extensions": "base"
            }
            
            print(f"调用高德地图API: {url}")
            print(f"参数: {params}")
            
            # 发送请求
            response = httpx.get(url, params=params, timeout=10.0)
            print(f"API响应状态码: {response.status_code}")
            
            # 解析响应
            data = response.json()
            print(f"API响应数据: {data}")
            
            pois = []
            if data.get("status") == "1" and "pois" in data:
                print(f"找到pois字段，长度: {len(data['pois'])}")
                for i, poi in enumerate(data['pois']):
                    print(f"POI {i}: {poi}")
                    # 确保poi是字典类型
                    if isinstance(poi, dict):
                        # 检查cityname是否匹配
                        poi_cityname = poi.get('cityname', '')
                        if city and poi_cityname and city not in poi_cityname:
                            print(f"跳过城市不匹配的POI: {poi_cityname}")
                            continue
                        
                        # 确保location字段存在且格式正确
                        location_str = poi.get('location', '0,0')
                        if location_str and ',' in location_str:
                            lon, lat = location_str.split(',')
                            try:
                                # 处理biz_ext字段可能是列表的情况
                                biz_ext = poi.get('biz_ext', {})
                                if isinstance(biz_ext, list):
                                    biz_ext = {}
                                
                                # 处理tel字段可能是列表的情况
                                tel = poi.get('tel', '')
                                if isinstance(tel, list):
                                    tel = ','.join(str(t) for t in tel) if tel else ''
                                    
                                poi_info = POIInfo(
                                    id=f"{city}_{poi.get('name', '').replace(' ', '_')}",
                                    name=poi.get('name', ''),
                                    address=poi.get('address', ''),
                                    location=Location(
                                        longitude=float(lon),
                                        latitude=float(lat)
                                    ),
                                    category=poi.get('type', ''),
                                    type=poi.get('type', '景点'),
                                    tel=tel,
                                    rating=biz_ext.get('rating', ''),
                                    photos=[]  # 后续可以从详情接口获取
                                )
                                pois.append(poi_info)
                            except Exception as loc_error:
                                print(f"解析经纬度失败: {loc_error}")
            else:
                print(f"API返回错误: {data.get('info', '未知错误')}")
            
            # 如果没有找到POI，尝试不限制城市
            if not pois and citylimit:
                print("未找到POI，尝试不限制城市搜索")
                params["citylimit"] = "false"
                response = httpx.get(url, params=params, timeout=10.0)
                data = response.json()
                print(f"不限制城市搜索结果: {data}")
                if data.get("status") == "1" and "pois" in data:
                    for i, poi in enumerate(data['pois']):
                        if isinstance(poi, dict):
                            # 确保location字段存在且格式正确
                            location_str = poi.get('location', '0,0')
                            if location_str and ',' in location_str:
                                lon, lat = location_str.split(',')
                                try:
                                    # 处理biz_ext字段可能是列表的情况
                                    biz_ext = poi.get('biz_ext', {})
                                    if isinstance(biz_ext, list):
                                        biz_ext = {}
                                    
                                    # 处理tel字段可能是列表的情况
                                    tel = poi.get('tel', '')
                                    if isinstance(tel, list):
                                        tel = ','.join(str(t) for t in tel) if tel else ''
                                        
                                    poi_info = POIInfo(
                                        id=f"{city}_{poi.get('name', '').replace(' ', '_')}",
                                        name=poi.get('name', ''),
                                        address=poi.get('address', ''),
                                        location=Location(
                                            longitude=float(lon),
                                            latitude=float(lat)
                                        ),
                                        category=poi.get('type', ''),
                                        type=poi.get('type', '景点'),
                                        tel=tel,
                                        rating=biz_ext.get('rating', ''),
                                        photos=[]  # 后续可以从详情接口获取
                                    )
                                    pois.append(poi_info)
                                except Exception as loc_error:
                                    print(f"解析经纬度失败: {loc_error}")
            
            print(f"最终POI列表长度: {len(pois)}")
            return pois
            
        except Exception as e:
            print(f"POI搜索失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return []
    
    def get_weather(self, city: str) -> List[WeatherInfo]:
        """
        查询天气
        
        Args:
            city: 城市
            
        Returns:
            天气信息列表
        """
        try:
            print(f"开始查询天气: city={city}")
            
            # 直接调用高德地图API
            url = "https://restapi.amap.com/v3/weather/weatherInfo"
            params = {
                "key": self.settings.amap_api_key,
                "city": city,
                "extensions": "all",
                "output": "json"
            }
            
            print(f"调用高德地图API: {url}")
            print(f"参数: {params}")
            
            # 发送请求
            response = httpx.get(url, params=params, timeout=10.0)
            print(f"API响应状态码: {response.status_code}")
            
            # 解析响应
            data = response.json()
            print(f"API响应数据: {data}")
            
            weather_list = []
            if data.get("status") == "1" and "forecasts" in data and len(data['forecasts']) > 0:
                forecast = data['forecasts'][0]  # 取第一个预报
                if 'casts' in forecast:
                    for cast in forecast['casts']:
                        weather_info = WeatherInfo(
                            date=cast.get('date', ''),
                            day_weather=cast.get('dayweather', ''),
                            night_weather=cast.get('nightweather', ''),
                            day_temp=int(cast.get('daytemp', 0)),
                            night_temp=int(cast.get('nighttemp', 0)),
                            wind_direction=cast.get('daywind', ''),
                            wind_power=cast.get('daypower', '')
                        )
                        weather_list.append(weather_info)
            
            # 如果没有找到天气信息，返回默认天气
            if not weather_list:
                print("未找到天气信息，返回默认天气")
                from datetime import datetime, timedelta
                for i in range(4):
                    date = (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d")
                    weather_info = WeatherInfo(
                        date=date,
                        day_weather="晴",
                        night_weather="多云",
                        day_temp=25,
                        night_temp=15,
                        wind_direction="南风",
                        wind_power="1-3级"
                    )
                    weather_list.append(weather_info)
            
            return weather_list
            
        except Exception as e:
            print(f"天气查询失败: {str(e)}")
            import traceback
            traceback.print_exc()
            # 异常时返回默认天气
            from datetime import datetime, timedelta
            weather_list = []
            for i in range(4):
                date = (datetime.now() + timedelta(days=i)).strftime("%Y-%m-%d")
                weather_info = WeatherInfo(
                    date=date,
                    day_weather="晴",
                    night_weather="多云",
                    day_temp=25,
                    night_temp=15,
                    wind_direction="南风",
                    wind_power="1-3级"
                )
                weather_list.append(weather_info)
            return weather_list
    
    def plan_route(self, origin: Location, destination: Location, mode: str = "driving") -> Dict[str, Any]:
        """
        规划路线
        
        Args:
            origin: 起点
            destination: 终点
            mode: 交通方式 (driving, walking, cycling, transit)
            
        Returns:
            路线规划结果
        """
        try:
            print(f"开始规划路线: {origin.longitude},{origin.latitude} -> {destination.longitude},{destination.latitude}, mode={mode}")
            
            # 直接调用高德地图API
            url = "https://restapi.amap.com/v3/direction/driving"
            if mode == "walking":
                url = "https://restapi.amap.com/v3/direction/walking"
            elif mode == "cycling":
                url = "https://restapi.amap.com/v4/direction/bicycling"
            elif mode == "transit":
                url = "https://restapi.amap.com/v3/direction/transit/integrated"
            
            params = {
                "key": self.settings.amap_api_key,
                "origin": f"{origin.longitude},{origin.latitude}",
                "destination": f"{destination.longitude},{destination.latitude}"
            }
            
            print(f"调用高德地图API: {url}")
            print(f"参数: {params}")
            
            # 发送请求
            response = httpx.get(url, params=params, timeout=10.0)
            print(f"API响应状态码: {response.status_code}")
            
            # 解析响应
            data = response.json()
            print(f"API响应数据: {data}")
            
            return data
            
        except Exception as e:
            print(f"路线规划失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return {}
    
    def geocode(self, address: str, city: str = "") -> Optional[Location]:
        """
        地理编码
        
        Args:
            address: 地址
            city: 城市
            
        Returns:
            经纬度位置
        """
        try:
            print(f"开始地理编码: address={address}, city={city}")
            
            # 直接调用高德地图API
            url = "https://restapi.amap.com/v3/geocode/geo"
            params = {
                "key": self.settings.amap_api_key,
                "address": address,
                "city": city,
                "output": "json"
            }
            
            print(f"调用高德地图API: {url}")
            print(f"参数: {params}")
            
            # 发送请求
            response = httpx.get(url, params=params, timeout=10.0)
            print(f"API响应状态码: {response.status_code}")
            
            # 解析响应
            data = response.json()
            print(f"API响应数据: {data}")
            
            if data.get('status') == '1' and data.get('geocodes'):
                geocode = data['geocodes'][0]
                location_str = geocode.get('location', '0,0')
                if location_str and ',' in location_str:
                    lon, lat = location_str.split(',')
                    return Location(longitude=float(lon), latitude=float(lat))
            
            return None
            
        except Exception as e:
            print(f"地理编码失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return None
    
    def get_poi_detail(self, poi_id: str) -> Optional[POIInfo]:
        """
        获取POI详情
        
        Args:
            poi_id: POI ID
            
        Returns:
            POI详情
        """
        try:
            print(f"开始获取POI详情: poi_id={poi_id}")
            
            # 直接调用高德地图API
            url = "https://restapi.amap.com/v3/place/detail"
            params = {
                "key": self.settings.amap_api_key,
                "id": poi_id,
                "output": "json"
            }
            
            print(f"调用高德地图API: {url}")
            print(f"参数: {params}")
            
            # 发送请求
            response = httpx.get(url, params=params, timeout=10.0)
            print(f"API响应状态码: {response.status_code}")
            
            # 解析响应
            data = response.json()
            print(f"API响应数据: {data}")
            
            if data.get('status') == '1' and data.get('pois'):
                poi = data['pois'][0]
                location_str = poi.get('location', '0,0')
                if location_str and ',' in location_str:
                    lon, lat = location_str.split(',')
                    return POIInfo(
                        id=poi.get('id', ''),
                        name=poi.get('name', ''),
                        address=poi.get('address', ''),
                        location=Location(longitude=float(lon), latitude=float(lat)),
                        category=poi.get('type', ''),
                        type=poi.get('type', '景点'),
                        tel=poi.get('tel', ''),
                        rating=poi.get('biz_ext', {}).get('rating', ''),
                        photos=[]  # 后续可以从详情接口获取
                    )
            
            return None
            
        except Exception as e:
            print(f"获取POI详情失败: {str(e)}")
            import traceback
            traceback.print_exc()
            return None


# 创建全局服务实例
_amap_service = None


def get_amap_service() -> AmapService:
    """获取高德地图服务实例(单例模式)"""
    global _amap_service
    
    if _amap_service is None:
        _amap_service = AmapService()
    
    return _amap_service
