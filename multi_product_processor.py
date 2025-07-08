#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
多产品类型批处理模块 - 支持处理不同产品类型的 URL 列表
"""

import os
import sys
import time
import logging
import argparse
import pathlib
import yaml
from typing import List, Dict, Optional
from datetime import datetime

from batch_processor import BatchProcessor
from pdf_processor_enhanced import read_prompt_from_file
from config_manager import config_manager

# 获取日志记录器
logger = logging.getLogger('pdf_processor.multi_product')


class MultiProductProcessor:
    """多产品类型批处理类，用于处理不同产品类型的 URL 列表"""
    
    def __init__(self, max_workers_per_product: int = 1):
        """
        初始化多产品类型批处理器
        
        Args:
            max_workers_per_product: 每个产品类型的最大并行工作线程数，默认为 1
        """
        self.max_workers_per_product = max_workers_per_product
        logger.info(f"初始化多产品类型批处理器，每个产品的最大并行线程数: {max_workers_per_product}")
        
        # 获取默认输出目录
        self.default_output_dir = config_manager.get_path('output_dir')
        
        # 统计信息
        self.stats = {
            'total_products': 0,
            'total_urls': 0,
            'success_urls': 0,
            'failed_urls': 0,
            'start_time': None,
            'end_time': None
        }
    
    def load_product_config(self, config_file: str) -> Dict:
        """
        加载产品配置文件
        
        Args:
            config_file: 配置文件路径
            
        Returns:
            Dict: 产品配置
        """
        try:
            with open(config_file, 'r', encoding='utf-8') as f:
                config = yaml.safe_load(f)
            
            logger.info(f"从 {config_file} 加载了产品配置")
            return config
        except Exception as e:
            logger.error(f"加载产品配置文件时出错: {e}")
            raise
    
    def process_all_products(self, config: Dict, output_base_dir: Optional[pathlib.Path] = None,
                           prompt_file: Optional[str] = None, prompt: Optional[str] = None) -> Dict:
        """
        处理所有产品类型
        
        Args:
            config: 产品配置
            output_base_dir: 基础输出目录
            prompt_file: 提示词文件路径
            prompt: 提示词内容
            
        Returns:
            Dict: 处理结果统计
        """
        if output_base_dir is None:
            output_base_dir = self.default_output_dir
        
        # 确保基础输出目录存在
        output_base_dir.mkdir(parents=True, exist_ok=True)
        
        # 获取提示词
        if prompt is None and prompt_file is not None:
            prompt = read_prompt_from_file(prompt_file)
        elif prompt is None:
            raise ValueError("必须提供提示词或提示词文件")
        
        # 开始处理
        self.stats['start_time'] = datetime.now()
        self.stats['total_products'] = len(config['products'])
        
        all_results = {}
        
        for product in config['products']:
            product_type = product['type']
            url_file = product['url_file']
            
            # 可以为每个产品类型指定不同的提示词
            product_prompt = product.get('prompt', prompt)
            product_prompt_file = product.get('prompt_file')
            
            if product_prompt is None and product_prompt_file is not None:
                product_prompt = read_prompt_from_file(product_prompt_file)
            
            logger.info(f"开始处理产品类型: {product_type}, URL文件: {url_file}")
            
            # 创建批处理器
            batch_processor = BatchProcessor(max_workers=self.max_workers_per_product)
            
            # 读取 URL 列表
            urls = batch_processor.read_urls_from_file(url_file)
            self.stats['total_urls'] += len(urls)
            
            # 设置输出目录
            output_dir = output_base_dir / product_type
            
            # 批量处理
            results = batch_processor.process_batch(urls, product_prompt, output_dir, product_type)
            
            # 更新统计信息
            self.stats['success_urls'] += results['stats']['success']
            self.stats['failed_urls'] += results['stats']['failed']
            
            # 保存结果
            all_results[product_type] = results
            
            # 生成产品报告
            report_path = output_dir / f"report_{product_type}_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(results['report'])
            
            logger.info(f"产品 {product_type} 处理完成，报告保存至: {report_path}")
        
        self.stats['end_time'] = datetime.now()
        self.stats['duration'] = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        # 生成总报告
        report = self._generate_overall_report(all_results)
        
        return {
            'stats': self.stats,
            'results': all_results,
            'report': report
        }
    
    def _generate_overall_report(self, all_results: Dict) -> str:
        """
        生成总体报告
        
        Args:
            all_results: 所有产品的处理结果
            
        Returns:
            str: 报告内容
        """
        report_lines = [
            "# 多产品类型批处理总报告",
            f"- 开始时间: {self.stats['start_time']}",
            f"- 结束时间: {self.stats['end_time']}",
            f"- 总耗时: {self.stats['duration']:.2f} 秒",
            f"- 产品类型数: {self.stats['total_products']}",
            f"- 总 URL 数: {self.stats['total_urls']}",
            f"- 成功处理数: {self.stats['success_urls']}",
            f"- 失败处理数: {self.stats['failed_urls']}",
            "\n## 各产品类型统计"
        ]
        
        for product_type, results in all_results.items():
            stats = results['stats']
            success_rate = (stats['success'] / stats['total']) * 100 if stats['total'] > 0 else 0
            
            report_lines.append(f"\n### {product_type}")
            report_lines.append(f"- 总 URL 数: {stats['total']}")
            report_lines.append(f"- 成功数: {stats['success']}")
            report_lines.append(f"- 失败数: {stats['failed']}")
            report_lines.append(f"- 成功率: {success_rate:.2f}%")
            report_lines.append(f"- 处理耗时: {stats['duration']:.2f} 秒")
        
        return "\n".join(report_lines)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='多产品类型 PDF 批处理工具')
    
    # 配置文件
    parser.add_argument('--config', '-c', required=True, help='产品配置文件路径')
    
    # 提示词参数组
    prompt_group = parser.add_mutually_exclusive_group(required=True)
    prompt_group.add_argument('--prompt', '-p', help='处理 PDF 的提示词')
    prompt_group.add_argument('--prompt-file', '-pf', help='包含提示词的文件路径')
    
    # 输出参数
    parser.add_argument('--output-dir', '-od', help='基础输出目录路径')
    
    # 处理参数
    parser.add_argument('--max-workers', '-mw', type=int, default=1, help='每个产品类型的最大并行工作线程数，默认为 1')
    parser.add_argument('--report-file', '-rf', help='保存总报告的文件路径')
    
    args = parser.parse_args()
    
    try:
        # 创建多产品处理器
        processor = MultiProductProcessor(max_workers_per_product=args.max_workers)
        
        # 加载产品配置
        config = processor.load_product_config(args.config)
        
        # 确定输出目录
        output_dir = None
        if args.output_dir:
            output_dir = pathlib.Path(args.output_dir)
        
        # 处理所有产品
        print(f"开始处理 {len(config['products'])} 个产品类型...")
        results = processor.process_all_products(
            config, output_dir, args.prompt_file, args.prompt
        )
        
        # 输出统计信息
        print(f"\n处理完成!")
        print(f"产品类型数: {results['stats']['total_products']}")
        print(f"总 URL 数: {results['stats']['total_urls']}")
        print(f"成功处理数: {results['stats']['success_urls']}")
        print(f"失败处理数: {results['stats']['failed_urls']}")
        print(f"总耗时: {results['stats']['duration']:.2f} 秒")
        
        # 保存总报告
        if args.report_file:
            report_path = pathlib.Path(args.report_file)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(results['report'])
            print(f"总报告已保存到: {report_path}")
        
    except Exception as e:
        logger.error(f"多产品处理过程中出错: {e}")
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
