#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
增强型多产品批处理模块 - 支持系统提示词和产品提示词组合的批量处理
"""

import os
import sys
import time
import yaml
import logging
import argparse
import pathlib
from datetime import datetime
from typing import Dict, List, Optional, Tuple, Any
from concurrent.futures import ThreadPoolExecutor

# 导入自定义模块
from batch_processor import BatchProcessor
from prompt_manager import prompt_manager

# 配置日志
logger = logging.getLogger(__name__)


class EnhancedProductProcessor:
    """增强型多产品批处理类，支持系统提示词和产品提示词组合"""
    
    def __init__(self):
        """初始化增强型多产品批处理器"""
        self.batch_processors = {}  # 存储各产品类型的批处理器
        self.start_time = None
        self.end_time = None
    
    def load_config(self, config_file: str) -> Dict:
        """
        加载产品配置文件
        
        Args:
            config_file: 配置文件路径
            
        Returns:
            Dict: 配置信息
        """
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            logger.info(f"成功加载配置文件: {config_file}")
            return config
        except Exception as e:
            logger.error(f"加载配置文件时出错: {str(e)}")
            raise
    
    def process_product(self, product_config: Dict, system_prompt_file: str, output_base_dir: Optional[str] = None) -> Dict:
        """
        处理单个产品类型
        
        Args:
            product_config: 产品配置信息
            system_prompt_file: 系统提示词文件路径
            output_base_dir: 输出基础目录，默认为None
            
        Returns:
            Dict: 处理结果统计
        """
        product_type = product_config['type']
        url_file = product_config['url_file']
        product_prompt_file = product_config['prompt_file']
        workers = product_config.get('workers', 1)
        
        # 确定输出目录
        if 'output_dir' in product_config:
            output_dir = product_config['output_dir']
        elif output_base_dir:
            output_dir = os.path.join(output_base_dir, product_type)
        else:
            output_dir = os.path.join('outputs', product_type)
        
        # 确保输出目录存在
        os.makedirs(output_dir, exist_ok=True)
        
        # 组合系统提示词和产品提示词
        combined_prompt = prompt_manager.get_combined_prompt(
            system_prompt_file, 
            product_type, 
            product_prompt_file
        )
        
        # 创建临时提示词文件
        temp_prompt_file = os.path.join(output_dir, f"combined_prompt_{int(time.time())}.txt")
        with open(temp_prompt_file, 'w', encoding='utf-8') as f:
            f.write(combined_prompt)
        
        # 创建批处理器
        batch_processor = BatchProcessor(max_workers=workers)
        self.batch_processors[product_type] = batch_processor
        
        # 读取URL列表
        urls = batch_processor.read_urls_from_file(url_file)
        
        # 处理该产品类型的所有URL
        logger.info(f"开始处理产品类型: {product_type}")
        result = batch_processor.process_batch(
            urls=urls,
            prompt=combined_prompt,
            output_dir=pathlib.Path(output_dir),
            product_type=product_type
        )
        
        # 删除临时提示词文件
        try:
            os.remove(temp_prompt_file)
        except:
            pass
        
        return result
    
    def process_all_products(self, config: Dict, system_prompt_file: Optional[str] = None, output_base_dir: Optional[str] = None) -> Dict:
        """
        处理所有产品类型
        
        Args:
            config: 配置信息
            system_prompt_file: 系统提示词文件路径，如果为None则使用配置中的默认值
            output_base_dir: 输出基础目录
            
        Returns:
            Dict: 处理结果统计
        """
        self.start_time = datetime.now()
        
        # 使用配置中的系统提示词或指定的系统提示词
        if system_prompt_file is None:
            system_prompt_file = config.get('system_prompt')
            if not system_prompt_file:
                raise ValueError("未指定系统提示词文件")
        
        # 处理结果统计
        results = {
            'total_products': len(config['products']),
            'total_urls': 0,
            'successful_urls': 0,
            'failed_urls': 0,
            'product_results': {}
        }
        
        # 处理每个产品类型
        for product_config in config['products']:
            product_type = product_config['type']
            logger.info(f"开始处理产品类型: {product_type}")
            
            product_result = self.process_product(product_config, system_prompt_file, output_base_dir)
            
            # 更新统计信息
            results['total_urls'] += product_result['stats']['total']
            results['successful_urls'] += product_result['stats']['success']
            results['failed_urls'] += product_result['stats']['failed']
            results['product_results'][product_type] = product_result
        
        self.end_time = datetime.now()
        results['duration'] = (self.end_time - self.start_time).total_seconds()
        
        # 生成总结报告
        self._generate_summary_report(results, output_base_dir or 'outputs')
        
        return results
    
    def compare_system_prompts(self, config: Dict, system_prompt_files: List[str], output_base_dir: Optional[str] = None) -> Dict:
        """
        比较不同系统提示词版本
        
        Args:
            config: 配置信息
            system_prompt_files: 系统提示词文件路径列表
            output_base_dir: 输出基础目录
            
        Returns:
            Dict: 比较结果
        """
        self.start_time = datetime.now()
        
        # 比较结果
        comparison_results = {
            'system_prompts': system_prompt_files,
            'product_results': {}
        }
        
        # 为每个系统提示词版本创建输出目录
        version_dirs = {}
        for i, prompt_file in enumerate(system_prompt_files):
            version_name = f"version_{i+1}"
            version_dir = os.path.join(output_base_dir or 'outputs', 'comparison', version_name)
            os.makedirs(version_dir, exist_ok=True)
            version_dirs[prompt_file] = version_dir
        
        # 对每个产品类型，使用不同的系统提示词版本进行处理
        for product_config in config['products']:
            product_type = product_config['type']
            comparison_results['product_results'][product_type] = {}
            
            for prompt_file in system_prompt_files:
                version_dir = version_dirs[prompt_file]
                product_output_dir = os.path.join(version_dir, product_type)
                
                # 创建产品输出目录
                os.makedirs(product_output_dir, exist_ok=True)
                
                # 复制产品配置并更新输出目录
                product_config_copy = product_config.copy()
                product_config_copy['output_dir'] = product_output_dir
                
                # 处理该产品类型
                result = self.process_product(product_config_copy, prompt_file)
                comparison_results['product_results'][product_type][os.path.basename(prompt_file)] = result
        
        self.end_time = datetime.now()
        comparison_results['duration'] = (self.end_time - self.start_time).total_seconds()
        
        # 生成比较报告
        self._generate_comparison_report(comparison_results, output_base_dir or 'outputs')
        
        return comparison_results
    
    def _generate_summary_report(self, results: Dict, output_dir: str) -> None:
        """
        生成总结报告
        
        Args:
            results: 处理结果统计
            output_dir: 输出目录
        """
        report_file = os.path.join(output_dir, f"summary_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# 多产品批处理总结报告\n\n")
            f.write(f"处理时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"完成时间: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总耗时: {results['duration']:.2f} 秒\n\n")
            
            f.write(f"产品类型数量: {results['total_products']}\n")
            f.write(f"总URL数量: {results['total_urls']}\n")
            f.write(f"成功处理: {results['successful_urls']}\n")
            f.write(f"处理失败: {results['failed_urls']}\n")
            f.write(f"成功率: {results['successful_urls'] / results['total_urls'] * 100:.2f}%\n\n")
            
            f.write("## 各产品类型处理结果\n\n")
            for product_type, product_result in results['product_results'].items():
                f.write(f"### {product_type}\n")
                f.write(f"URL数量: {product_result['stats']['total']}\n")
                f.write(f"成功处理: {product_result['stats']['success']}\n")
                f.write(f"处理失败: {product_result['stats']['failed']}\n")
                f.write(f"处理耗时: {product_result['stats']['duration']:.2f} 秒\n")
                f.write(f"成功率: {product_result['stats']['success'] / product_result['stats']['total'] * 100:.2f}%\n\n")
        
        logger.info(f"总结报告已生成: {report_file}")
    
    def _generate_comparison_report(self, results: Dict, output_dir: str) -> None:
        """
        生成比较报告
        
        Args:
            results: 比较结果
            output_dir: 输出目录
        """
        report_file = os.path.join(output_dir, f"comparison_report_{datetime.now().strftime('%Y%m%d_%H%M%S')}.txt")
        
        with open(report_file, 'w', encoding='utf-8') as f:
            f.write("# 系统提示词版本比较报告\n\n")
            f.write(f"处理时间: {self.start_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"完成时间: {self.end_time.strftime('%Y-%m-%d %H:%M:%S')}\n")
            f.write(f"总耗时: {results['duration']:.2f} 秒\n\n")
            
            f.write("## 系统提示词版本\n\n")
            for i, prompt_file in enumerate(results['system_prompts']):
                f.write(f"版本 {i+1}: {prompt_file}\n")
            f.write("\n")
            
            f.write("## 各产品类型比较结果\n\n")
            for product_type, versions in results['product_results'].items():
                f.write(f"### {product_type}\n\n")
                
                # 创建比较表格
                f.write("| 版本 | URL数量 | 成功处理 | 处理失败 | 成功率 | 处理耗时(秒) |\n")
                f.write("|------|--------|----------|----------|--------|-------------|\n")
                
                for version_name, result in versions.items():
                    success_rate = result['stats']['success'] / result['stats']['total'] * 100 if result['stats']['total'] > 0 else 0
                    f.write(f"| {version_name} | {result['stats']['total']} | {result['stats']['success']} | {result['stats']['failed']} | {success_rate:.2f}% | {result['stats']['duration']:.2f} |\n")
                
                f.write("\n")
        
        logger.info(f"比较报告已生成: {report_file}")


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='增强型多产品批处理工具')
    parser.add_argument('--config', required=True, help='产品配置文件路径')
    parser.add_argument('--system-prompt', help='系统提示词文件路径，覆盖配置文件中的设置')
    parser.add_argument('--compare-system-prompts', help='比较多个系统提示词版本，用逗号分隔文件路径')
    parser.add_argument('--output-dir', help='输出基础目录')
    
    args = parser.parse_args()
    
    # 配置日志
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )
    
    try:
        processor = EnhancedProductProcessor()
        config = processor.load_config(args.config)
        
        if args.compare_system_prompts:
            # 比较多个系统提示词版本
            system_prompt_files = args.compare_system_prompts.split(',')
            results = processor.compare_system_prompts(config, system_prompt_files, args.output_dir)
            logger.info(f"系统提示词版本比较完成，共比较了 {len(system_prompt_files)} 个版本")
        else:
            # 使用单个系统提示词处理所有产品
            results = processor.process_all_products(config, args.system_prompt, args.output_dir)
            logger.info(f"所有产品处理完成，共处理了 {results['total_urls']} 个URL，成功 {results['successful_urls']} 个，失败 {results['failed_urls']} 个")
        
    except Exception as e:
        logger.error(f"处理过程中出错: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == '__main__':
    main()
