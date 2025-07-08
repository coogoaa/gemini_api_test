#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
提示词管理模块 - 负责加载、组合和管理提示词
"""

import os
import logging
from typing import Dict, List, Optional, Tuple

# 配置日志
logger = logging.getLogger(__name__)

class PromptManager:
    """提示词管理类，负责加载和组合系统提示词与产品提示词"""
    
    def __init__(self):
        """初始化提示词管理器"""
        self.system_prompts = {}  # 存储已加载的系统提示词
        self.product_prompts = {}  # 存储已加载的产品提示词
    
    def load_prompt_from_file(self, file_path: str) -> str:
        """
        从文件加载提示词
        
        Args:
            file_path: 提示词文件路径
            
        Returns:
            str: 提示词内容
            
        Raises:
            FileNotFoundError: 文件不存在时抛出
        """
        try:
            with open(file_path, 'r', encoding='utf-8') as f:
                prompt = f.read().strip()
            logger.debug(f"成功加载提示词文件: {file_path}")
            return prompt
        except FileNotFoundError:
            logger.error(f"提示词文件不存在: {file_path}")
            raise FileNotFoundError(f"提示词文件不存在: {file_path}")
        except Exception as e:
            logger.error(f"加载提示词文件时出错: {file_path}, 错误: {str(e)}")
            raise
    
    def load_system_prompt(self, prompt_file: str, prompt_name: Optional[str] = None) -> str:
        """
        加载系统提示词
        
        Args:
            prompt_file: 系统提示词文件路径
            prompt_name: 提示词名称，用于缓存，默认使用文件名
            
        Returns:
            str: 系统提示词内容
        """
        if prompt_name is None:
            prompt_name = os.path.basename(prompt_file)
        
        # 如果已加载过，直接返回缓存的提示词
        if prompt_name in self.system_prompts:
            return self.system_prompts[prompt_name]
        
        # 加载提示词并缓存
        prompt = self.load_prompt_from_file(prompt_file)
        self.system_prompts[prompt_name] = prompt
        return prompt
    
    def load_product_prompt(self, product_type: str, prompt_file: str) -> str:
        """
        加载产品提示词
        
        Args:
            product_type: 产品类型
            prompt_file: 产品提示词文件路径
            
        Returns:
            str: 产品提示词内容
        """
        # 如果已加载过，直接返回缓存的提示词
        if product_type in self.product_prompts:
            return self.product_prompts[product_type]
        
        # 加载提示词并缓存
        prompt = self.load_prompt_from_file(prompt_file)
        self.product_prompts[product_type] = prompt
        return prompt
    
    def combine_prompts(self, system_prompt: str, product_prompt: str) -> str:
        """
        组合系统提示词和产品提示词
        
        Args:
            system_prompt: 系统提示词内容
            product_prompt: 产品提示词内容
            
        Returns:
            str: 组合后的完整提示词
        """
        # 简单组合系统提示词和产品提示词
        combined_prompt = f"{system_prompt}\n\n{product_prompt}"
        return combined_prompt
    
    def get_combined_prompt(self, system_prompt_file: str, product_type: str, product_prompt_file: str) -> str:
        """
        获取组合后的完整提示词
        
        Args:
            system_prompt_file: 系统提示词文件路径
            product_type: 产品类型
            product_prompt_file: 产品提示词文件路径
            
        Returns:
            str: 组合后的完整提示词
        """
        # 加载系统提示词和产品提示词
        system_prompt = self.load_system_prompt(system_prompt_file)
        product_prompt = self.load_product_prompt(product_type, product_prompt_file)
        
        # 组合提示词
        combined_prompt = self.combine_prompts(system_prompt, product_prompt)
        logger.info(f"已生成产品 {product_type} 的组合提示词")
        
        return combined_prompt
    
    def get_prompt_versions(self, prompt_dir: str) -> List[str]:
        """
        获取指定目录下的所有提示词版本
        
        Args:
            prompt_dir: 提示词目录
            
        Returns:
            List[str]: 提示词文件路径列表
        """
        prompt_files = []
        try:
            for file in os.listdir(prompt_dir):
                if file.endswith('.txt'):
                    prompt_files.append(os.path.join(prompt_dir, file))
            return sorted(prompt_files)
        except Exception as e:
            logger.error(f"获取提示词版本时出错: {str(e)}")
            return []
    
    def replace_variables(self, prompt: str, variables: Dict[str, str]) -> str:
        """
        替换提示词中的变量
        
        Args:
            prompt: 提示词内容
            variables: 变量字典，键为变量名，值为替换值
            
        Returns:
            str: 替换变量后的提示词
        """
        result = prompt
        for var_name, var_value in variables.items():
            placeholder = f"{{{var_name}}}"
            result = result.replace(placeholder, var_value)
        return result


# 单例模式，全局提示词管理器
prompt_manager = PromptManager()


def load_and_combine_prompts(system_prompt_file: str, product_type: str, product_prompt_file: str) -> str:
    """
    加载并组合系统提示词和产品提示词的便捷函数
    
    Args:
        system_prompt_file: 系统提示词文件路径
        product_type: 产品类型
        product_prompt_file: 产品提示词文件路径
        
    Returns:
        str: 组合后的完整提示词
    """
    return prompt_manager.get_combined_prompt(system_prompt_file, product_type, product_prompt_file)
