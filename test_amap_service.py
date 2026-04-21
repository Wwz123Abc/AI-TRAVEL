from backend.app.services.amap_service import get_amap_service

# 测试高德地图服务
def test_amap_service():
    print("测试高德地图服务...")
    
    # 获取高德地图服务实例
    amap_service = get_amap_service()
    
    # 测试POI搜索
    print("测试POI搜索...")
    pois = amap_service.search_poi("景点", "上海")
    print(f"找到 {len(pois)} 个景点")
    for i, poi in enumerate(pois[:5]):
        print(f"  {i+1}. {poi.name} - {poi.address}")
    
    # 测试天气查询
    print("测试天气查询...")
    weather = amap_service.get_weather("上海")
    print(f"找到 {len(weather)} 天天气")
    for w in weather:
        print(f"  {w.date}: {w.day_weather}, {w.day_temp}°C")

if __name__ == "__main__":
    test_amap_service()
