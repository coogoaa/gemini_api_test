#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
API 请求频率控制模块 - 使用令牌桶算法限制请求频率
"""

import time
import logging
import functools
from ratelimit import limits, sleep_and_retry
from config_manager import config_manager

# 获取日志记录器
logger = logging.getLogger('pdf_processor.rate_limiter')


class RateLimiter:
    """API 请求频率控制类，使用令牌桶算法限制请求频率"""
    
    def __init__(self):
        """初始化频率控制器"""
        # 从配置中获取频率限制参数
        self.requests_per_minute = config_manager.get('rate_limit', 'requests_per_minute', 10)
        self.max_retries = config_manager.get('rate_limit', 'max_retries', 3)
        self.retry_delay = config_manager.get('rate_limit', 'retry_delay', 5)
        
        # 计算每次请求的时间间隔（秒）
        self.period = 60 / self.requests_per_minute
        
        logger.info(f"初始化频率控制器: 每分钟最大请求数={self.requests_per_minute}, "
                   f"最大重试次数={self.max_retries}, 重试延迟={self.retry_delay}秒")
    
    def rate_limited_api_call(self, func):
        """
        装饰器: 限制API调用频率，并在失败时自动重试
        
        Args:
            func: 要装饰的函数
            
        Returns:
            装饰后的函数
        """
        # 使用ratelimit库限制调用频率
        @sleep_and_retry
        @limits(calls=self.requests_per_minute, period=60)
        def rate_limited_function(*args, **kwargs):
            return func(*args, **kwargs)
        
        @functools.wraps(func)
        def wrapper(*args, **kwargs):
            """添加重试逻辑的包装函数"""
            retries = 0
            last_exception = None
            
            while retries <= self.max_retries:
                try:
                    if retries > 0:
                        logger.info(f"重试 API 调用 (尝试 {retries}/{self.max_retries})")
                    
                    # 调用频率受限的函数
                    return rate_limited_function(*args, **kwargs)
                    
                except Exception as e:
                    last_exception = e
                    retries += 1
                    
                    if retries <= self.max_retries:
                        logger.warning(f"API 调用失败: {str(e)}. 将在 {self.retry_delay} 秒后重试...")
                        time.sleep(self.retry_delay)
                    else:
                        logger.error(f"API 调用失败，已达到最大重试次数: {str(e)}")
            
            # 如果所有重试都失败，抛出最后一个异常
            raise last_exception
        
        return wrapper


# 创建全局频率控制器实例
rate_limiter = RateLimiter()


if __name__ == "__main__":
    # 测试频率控制器
    @rate_limiter.rate_limited_api_call
    def test_api_call(n):
        print(f"API调用 {n}")
        if n % 3 == 0:
            raise Exception("模拟API调用失败")
        return n
    
    # 测试10次调用
    for i in range(1, 11):
        try:
            result = test_api_call(i)
            print(f"调用成功: {result}")
        except Exception as e:
            print(f"调用最终失败: {e}")
