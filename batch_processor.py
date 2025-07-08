#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
批量处理模块 - 支持从文件批量读取 URL 和提示词进行处理
"""

import os
import sys
import time
import logging
import argparse
import pathlib
from typing import List, Dict, Optional, Union
from datetime import datetime
from concurrent.futures import ThreadPoolExecutor

from tqdm import tqdm

from config_manager import config_manager
from pdf_processor_enhanced import process_url_pdf, read_prompt_from_file, save_output

# 获取日志记录器
logger = logging.getLogger('pdf_processor.batch')


class BatchProcessor:
    """批量处理类，用于处理多个 URL"""
    
    def __init__(self, max_workers: int = 1):
        """
        初始化批量处理器
        
        Args:
            max_workers: 最大并行工作线程数，默认为 1（串行处理）
        """
        self.max_workers = max_workers
        logger.info(f"初始化批量处理器，最大并行线程数: {max_workers}")
        
        # 获取默认输出目录
        self.default_output_dir = config_manager.get_path('output_dir')
        
        # 统计信息
        self.stats = {
            'total': 0,
            'success': 0,
            'failed': 0,
            'start_time': None,
            'end_time': None
        }
    
    def read_urls_from_file(self, url_file: Union[str, pathlib.Path]) -> List[str]:
        """
        从文件中读取 URL 列表
        
        Args:
            url_file: URL 文件路径
            
        Returns:
            List[str]: URL 列表
        """
        try:
            with open(url_file, 'r', encoding='utf-8') as f:
                urls = [line.strip() for line in f if line.strip() and not line.strip().startswith('#')]
            
            logger.info(f"从文件 {url_file} 中读取了 {len(urls)} 个 URL")
            return urls
        except Exception as e:
            logger.error(f"读取 URL 文件时出错: {e}")
            raise
    
    def process_single_url(self, url: str, prompt: str, output_dir: Optional[pathlib.Path] = None,
                          product_type: Optional[str] = None) -> Dict:
        """
        处理单个 URL
        
        Args:
            url: PDF 文件的 URL
            prompt: 提示词
            output_dir: 输出目录
            product_type: 产品类型，用于组织输出目录
            
        Returns:
            Dict: 处理结果信息
        """
        result = {
            'url': url,
            'success': False,
            'output_path': None,
            'error': None,
            'start_time': datetime.now(),
            'end_time': None,
            'duration': None
        }
        
        try:
            logger.info(f"开始处理 URL: {url}")
            
            # 确定输出目录
            if output_dir is None:
                output_dir = self.default_output_dir
            
            if product_type:
                output_dir = output_dir / product_type
            
            # 确保输出目录存在
            output_dir.mkdir(parents=True, exist_ok=True)
            
            # 生成输出文件名
            filename = url.split('/')[-1]
            if '?' in filename:
                filename = filename.split('?')[0]
            if not filename.endswith('.pdf'):
                filename = f"url_pdf_{int(time.time())}"
            
            timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
            output_filename = f"{filename.replace('.pdf', '')}_{timestamp}.txt"
            output_path = output_dir / output_filename
            
            # 处理 PDF
            output_content = process_url_pdf(url, prompt)
            
            # 保存输出
            save_output(output_content, output_path)
            
            # 更新结果
            result['success'] = True
            result['output_path'] = str(output_path)
            
        except Exception as e:
            logger.error(f"处理 URL {url} 时出错: {e}")
            result['error'] = str(e)
        
        finally:
            result['end_time'] = datetime.now()
            result['duration'] = (result['end_time'] - result['start_time']).total_seconds()
            return result
    
    def process_batch(self, urls: List[str], prompt: str, output_dir: Optional[pathlib.Path] = None,
                     product_type: Optional[str] = None) -> Dict:
        """
        批量处理多个 URL
        
        Args:
            urls: URL 列表
            prompt: 提示词
            output_dir: 输出目录
            product_type: 产品类型，用于组织输出目录
            
        Returns:
            Dict: 批处理结果统计
        """
        self.stats['total'] = len(urls)
        self.stats['start_time'] = datetime.now()
        
        results = []
        
        if self.max_workers > 1:
            # 并行处理
            with ThreadPoolExecutor(max_workers=self.max_workers) as executor:
                futures = []
                for url in urls:
                    future = executor.submit(
                        self.process_single_url, url, prompt, output_dir, product_type
                    )
                    futures.append(future)
                
                # 使用 tqdm 显示进度
                for future in tqdm(futures, desc="处理进度", unit="个"):
                    result = future.result()
                    results.append(result)
                    if result['success']:
                        self.stats['success'] += 1
                    else:
                        self.stats['failed'] += 1
        else:
            # 串行处理
            for url in tqdm(urls, desc="处理进度", unit="个"):
                result = self.process_single_url(url, prompt, output_dir, product_type)
                results.append(result)
                if result['success']:
                    self.stats['success'] += 1
                else:
                    self.stats['failed'] += 1
        
        self.stats['end_time'] = datetime.now()
        self.stats['duration'] = (self.stats['end_time'] - self.stats['start_time']).total_seconds()
        
        # 生成报告
        report = self._generate_report(results)
        
        return {
            'stats': self.stats,
            'results': results,
            'report': report
        }
    
    def _generate_report(self, results: List[Dict]) -> str:
        """
        生成批处理报告
        
        Args:
            results: 处理结果列表
            
        Returns:
            str: 报告内容
        """
        report_lines = [
            "# 批处理报告",
            f"- 开始时间: {self.stats['start_time']}",
            f"- 结束时间: {self.stats['end_time']}",
            f"- 总耗时: {self.stats['duration']:.2f} 秒",
            f"- 总处理数: {self.stats['total']}",
            f"- 成功数: {self.stats['success']}",
            f"- 失败数: {self.stats['failed']}",
            "\n## 详细结果"
        ]
        
        for i, result in enumerate(results, 1):
            status = "✅ 成功" if result['success'] else "❌ 失败"
            report_lines.append(f"\n### {i}. {status} - {result['url']}")
            report_lines.append(f"- 耗时: {result['duration']:.2f} 秒")
            
            if result['success']:
                report_lines.append(f"- 输出文件: {result['output_path']}")
            else:
                report_lines.append(f"- 错误信息: {result['error']}")
        
        return "\n".join(report_lines)


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='PDF 批量处理工具 - 使用 Google Gemini API 批量处理 PDF 文件')
    
    # 输入参数
    parser.add_argument('--url-file', '-uf', required=True, help='包含 URL 列表的文件路径')
    
    # 提示词参数组
    prompt_group = parser.add_mutually_exclusive_group(required=True)
    prompt_group.add_argument('--prompt', '-p', help='处理 PDF 的提示词')
    prompt_group.add_argument('--prompt-file', '-pf', help='包含提示词的文件路径')
    
    # 输出参数
    parser.add_argument('--output-dir', '-od', help='输出目录路径')
    parser.add_argument('--product-type', '-pt', help='产品类型，用于组织输出目录')
    
    # 处理参数
    parser.add_argument('--max-workers', '-mw', type=int, default=1, help='最大并行工作线程数，默认为 1（串行处理）')
    parser.add_argument('--report-file', '-rf', help='保存报告的文件路径')
    
    args = parser.parse_args()
    
    try:
        # 获取提示词
        if args.prompt:
            prompt = args.prompt
        else:
            prompt = read_prompt_from_file(args.prompt_file)
        
        # 读取 URL 列表
        batch_processor = BatchProcessor(max_workers=args.max_workers)
        urls = batch_processor.read_urls_from_file(args.url_file)
        
        # 确定输出目录
        output_dir = None
        if args.output_dir:
            output_dir = pathlib.Path(args.output_dir)
        
        # 批量处理
        print(f"开始批量处理 {len(urls)} 个 URL...")
        results = batch_processor.process_batch(urls, prompt, output_dir, args.product_type)
        
        # 输出统计信息
        print(f"\n处理完成!")
        print(f"总数: {results['stats']['total']}")
        print(f"成功: {results['stats']['success']}")
        print(f"失败: {results['stats']['failed']}")
        print(f"总耗时: {results['stats']['duration']:.2f} 秒")
        
        # 保存报告
        if args.report_file:
            report_path = pathlib.Path(args.report_file)
            report_path.parent.mkdir(parents=True, exist_ok=True)
            with open(report_path, 'w', encoding='utf-8') as f:
                f.write(results['report'])
            print(f"报告已保存到: {report_path}")
        
    except Exception as e:
        logger.error(f"批处理过程中出错: {e}")
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
