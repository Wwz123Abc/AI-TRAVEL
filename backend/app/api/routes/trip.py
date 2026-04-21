"""旅行规划API路由"""

import asyncio
from fastapi import APIRouter, HTTPException
from ...models.schemas import (
    TripRequest,
    TripPlanResponse,
    ErrorResponse
)
from ...agents.trip_planner_agent import get_trip_planner_agent

router = APIRouter(prefix="/trip", tags=["旅行规划"])


@router.post(
    "/plan",
    response_model=TripPlanResponse,
    summary="生成旅行计划",
    description="根据用户输入的旅行需求,生成详细的旅行计划"
)
async def plan_trip(request: TripRequest):
    """
    生成旅行计划

    Args:
        request: 旅行请求参数

    Returns:
        旅行计划响应
    """
    print(f"\n{'='*80}")
    print(f"收到旅行规划请求:")
    print(f"   城市: {request.city}")
    print(f"   日期: {request.start_date} - {request.end_date}")
    print(f"   天数: {request.travel_days}")
    print(f"   交通方式: {request.transportation}")
    print(f"   住宿偏好: {request.accommodation}")
    print(f"   旅行偏好: {request.preferences}")
    print(f"{'='*80}\n")

    try:
        # 获取Agent实例
        print("步骤0: 获取多智能体系统实例...")
        agent = get_trip_planner_agent()
        print("✓ 多智能体系统实例获取成功")

        # 生成旅行计划 - 使用线程池避免阻塞事件循环
        print("步骤1: 开始生成旅行计划...")
        trip_plan = await asyncio.to_thread(agent.plan_trip, request)
        print("✓ 旅行计划生成成功")

        print("步骤2: 准备返回响应...")
        print("旅行计划生成成功,准备返回响应\n")

        return TripPlanResponse(
            success=True,
            message="旅行计划生成成功",
            data=trip_plan
        )

    except Exception as e:
        print(f"生成旅行计划失败: {str(e)}")
        import traceback
        traceback.print_exc()
        raise HTTPException(
            status_code=500,
            detail=f"生成旅行计划失败: {str(e)}"
        )


@router.get(
    "/health",
    summary="健康检查",
    description="检查旅行规划服务是否正常"
)
async def health_check():
    """健康检查"""
    try:
        # 检查Agent是否可用
        agent = get_trip_planner_agent()
        
        return {
            "status": "healthy",
            "service": "trip-planner",
            "attraction_agent_tools": len(agent.attraction_agent.list_tools()),
            "weather_agent_tools": len(agent.weather_agent.list_tools()),
            "hotel_agent_tools": len(agent.hotel_agent.list_tools())
        }
    except Exception as e:
        raise HTTPException(
            status_code=503,
            detail=f"服务不可用: {str(e)}"
        )

