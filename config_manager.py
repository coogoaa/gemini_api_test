#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
配置管理模块 - 负责加载和管理系统配置
"""

import os
import yaml
import logging
import logging.config
from pathlib import Path


class ConfigManager:
    """配置管理类，负责加载和访问系统配置"""
    
    def __init__(self, config_path=None):
        """
        初始化配置管理器
        
        Args:
            config_path: 配置文件路径，如果为None则使用默认路径
        """
        self.base_dir = Path(os.path.dirname(os.path.abspath(__file__)))
        self.config_dir = self.base_dir / 'config'
        
        # 如果未指定配置文件路径，使用默认路径
        if config_path is None:
            config_path = self.config_dir / 'config.yaml'
        else:
            config_path = Path(config_path)
            
        # 加载配置
        self.config = self._load_config(config_path)
        
        # 设置日志
        self._setup_logging()
        
    def _load_config(self, config_path):
        """
        从YAML文件加载配置
        
        Args:
            config_path: 配置文件路径
            
        Returns:
            dict: 配置字典
        """
        try:
            with open(config_path, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
                return config
        except Exception as e:
            print(f"无法加载配置文件: {e}")
            # 返回默认配置
            return {
                'api': {'model': 'gemini-2.5-flash'},
                'rate_limit': {'requests_per_minute': 10, 'max_retries': 3, 'retry_delay': 5},
                'paths': {'output_dir': 'outputs', 'log_dir': 'logs'},
                'processing': {'timeout': 60, 'large_file_threshold': 20}
            }
    
    def _setup_logging(self):
        """设置日志系统"""
        log_config_path = self.config_dir / 'logging_config.yaml'
        
        if os.path.exists(log_config_path):
            with open(log_config_path, 'r', encoding='utf-8') as f:
                log_config = yaml.safe_load(f)
                
                # 确保日志目录存在
                log_dir = self.base_dir / self.config['paths']['log_dir']
                log_dir.mkdir(exist_ok=True)
                
                # 更新日志文件路径
                for handler in log_config['handlers'].values():
                    if 'filename' in handler:
                        handler['filename'] = str(log_dir / Path(handler['filename']).name)
                
                logging.config.dictConfig(log_config)
        else:
            # 基本日志配置
            logging.basicConfig(
                level=logging.INFO,
                format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
            )
    
    def get(self, section, key=None, default=None):
        """
        获取配置值
        
        Args:
            section: 配置节名称
            key: 配置键名称，如果为None则返回整个节
            default: 默认值，当配置不存在时返回
            
        Returns:
            配置值或默认值
        """
        if section not in self.config:
            return default
        
        if key is None:
            return self.config[section]
        
        return self.config[section].get(key, default)
    
    def get_path(self, path_name):
        """
        获取配置中定义的路径
        
        Args:
            path_name: 路径名称
            
        Returns:
            Path: 完整路径对象
        """
        path = self.get('paths', path_name)
        if path:
            return self.base_dir / path
        return None


# 创建全局配置管理器实例
config_manager = ConfigManager()


if __name__ == "__main__":
    # 测试配置加载
    print(f"API模型: {config_manager.get('api', 'model')}")
    print(f"输出目录: {config_manager.get_path('output_dir')}")
