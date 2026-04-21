#!/usr/bin/env python3
"""
测试高德地图服务
"""

import sys
import os

# 添加项目根目录到Python路径
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from app.services.amap_service import get_amap_mcp_tool, AmapService


def test_mcp_tool_initialization():
    """测试MCP工具初始化"""
    print("\n=== 测试MCP工具初始化 ===")
    try:
        mcp_tool = get_amap_mcp_tool()
        print("MCP工具初始化成功")
        if hasattr(mcp_tool, '_available_tools'):
            print(f"可用工具数量: {len(mcp_tool._available_tools)}")
            for tool in mcp_tool._available_tools:
                print(f"工具名称: {tool.get('name', 'unknown')}")
        else:
            print("MCP工具没有_available_tools属性")
    except Exception as e:
        print(f"MCP工具初始化失败: {e}")
        import traceback
        traceback.print_exc()


def test_poi_search():
    """测试POI搜索"""
    print("\n=== 测试POI搜索 ===")
    try:
        amap_service = AmapService()
        print("AmapService初始化成功")
        
        # 测试搜索故宫
        pois = amap_service.search_poi(keywords="故宫", city="北京")
        print(f"POI搜索结果数量: {len(pois)}")
        for poi in pois:
            print(f"POI: {poi.name}, 地址: {poi.address}, 经纬度: {poi.location.longitude}, {poi.location.latitude}")
    except Exception as e:
        print(f"POI搜索失败: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    test_mcp_tool_initialization()
    test_poi_search()
