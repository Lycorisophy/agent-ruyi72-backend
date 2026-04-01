"""
API 中间件配置

包含 CORS、限流、日志等中间件
"""

import time
from typing import Callable

from fastapi import FastAPI, Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.middleware.cors import CORSMiddleware

from src.config import settings
from src.logger import api_logger, get_logger

# 获取中间件 logger
middleware_logger = get_logger("src.api.middleware")


# ============================================================================
# CORS 中间件
# ============================================================================

def setup_cors(app: FastAPI):
    """配置 CORS 中间件"""
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.server.cors_origins,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )
    middleware_logger.info(f"CORS configured for origins: {settings.server.cors_origins}")


# ============================================================================
# 限流中间件
# ============================================================================

class RateLimitMiddleware(BaseHTTPMiddleware):
    """简单的内存限流中间件"""
    
    def __init__(self, app, max_requests: int = 60, window_seconds: int = 60):
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._requests: dict[str, list[float]] = {}
    
    def _get_client_ip(self, request: Request) -> str:
        """获取客户端 IP"""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"
    
    def _is_rate_limited(self, client_ip: str) -> bool:
        """检查是否超限"""
        current_time = time.time()
        
        # 获取该 IP 的请求记录
        if client_ip not in self._requests:
            self._requests[client_ip] = []
        
        # 清理过期的请求记录
        self._requests[client_ip] = [
            t for t in self._requests[client_ip]
            if current_time - t < self.window_seconds
        ]
        
        # 检查是否超限
        if len(self._requests[client_ip]) >= self.max_requests:
            return True
        
        # 记录本次请求
        self._requests[client_ip].append(current_time)
        return False
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求"""
        # 跳过非 API 路径
        if not request.url.path.startswith("/api/"):
            return await call_next(request)
        
        client_ip = self._get_client_ip(request)
        
        if self._is_rate_limited(client_ip):
            middleware_logger.warning(f"Rate limit exceeded for IP: {client_ip}")
            return Response(
                content='{"error": "Rate limit exceeded"}',
                status_code=429,
                media_type="application/json",
            )
        
        return await call_next(request)


def setup_rate_limit(app: FastAPI, max_requests: int = 60, window_seconds: int = 60):
    """配置限流中间件"""
    app.add_middleware(RateLimitMiddleware, max_requests=max_requests, window_seconds=window_seconds)
    middleware_logger.info(f"Rate limit configured: {max_requests} req/{window_seconds}s")


# ============================================================================
# 请求日志中间件
# ============================================================================

class LoggingMiddleware(BaseHTTPMiddleware):
    """请求日志中间件"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求"""
        start_time = time.time()
        
        # 记录请求
        middleware_logger.debug(f"Request: {request.method} {request.url.path}")
        
        # 处理请求
        response = await call_next(request)
        
        # 计算耗时
        duration = time.time() - start_time
        
        # 记录响应
        middleware_logger.info(
            f"Response: {request.method} {request.url.path} - {response.status_code} ({duration:.3f}s)"
        )
        
        # 添加耗时头
        response.headers["X-Process-Time"] = str(duration)
        
        return response


def setup_logging_middleware(app: FastAPI):
    """配置日志中间件"""
    app.add_middleware(LoggingMiddleware)
    middleware_logger.info("Logging middleware configured")


# ============================================================================
# 请求 ID 中间件
# ============================================================================

class RequestIDMiddleware(BaseHTTPMiddleware):
    """请求 ID 中间件"""
    
    async def dispatch(self, request: Request, call_next: Callable) -> Response:
        """处理请求"""
        import uuid
        
        request_id = request.headers.get("X-Request-ID") or str(uuid.uuid4())
        
        # 添加到请求状态
        request.state.request_id = request_id
        
        # 处理请求
        response = await call_next(request)
        
        # 添加到响应头
        response.headers["X-Request-ID"] = request_id
        
        return response


def setup_request_id(app: FastAPI):
    """配置请求 ID 中间件"""
    app.add_middleware(RequestIDMiddleware)
    middleware_logger.info("Request ID middleware configured")


# ============================================================================
# 全局中间件配置
# ============================================================================

def setup_middlewares(app: FastAPI):
    """配置所有中间件"""
    setup_cors(app)
    setup_request_id(app)
    setup_logging_middleware(app)
    setup_rate_limit(app, max_requests=100, window_seconds=60)
    middleware_logger.info("All middlewares configured")


__all__ = [
    "setup_cors",
    "setup_rate_limit",
    "setup_logging_middleware",
    "setup_request_id",
    "setup_middlewares",
    "RateLimitMiddleware",
    "LoggingMiddleware",
]
