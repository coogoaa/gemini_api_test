#!/usr/bin/env python3
# -*- coding: utf-8 -*-

"""
增强版 PDF 处理模块 - 支持从文件读取提示词和指定输出目录
"""

import os
import sys
import time
import tempfile
import pathlib
import logging
import argparse
from typing import Union, Optional
from datetime import datetime

import httpx
import PyPDF2
import google.generativeai as genai
from dotenv import load_dotenv
from tqdm import tqdm

from config_manager import config_manager
from rate_limiter import rate_limiter

# 获取日志记录器
logger = logging.getLogger('pdf_processor')

# 加载环境变量
load_dotenv()

# 初始化 Gemini API 客户端
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY 环境变量未设置。请在 .env 文件中设置它。")

genai.configure(api_key=API_KEY)


def get_file_size(file_path: Union[str, pathlib.Path]) -> int:
    """
    获取文件大小（以字节为单位）
    
    Args:
        file_path: 文件路径
        
    Returns:
        int: 文件大小（字节）
    """
    return os.path.getsize(file_path)


def is_large_file(file_size: int) -> bool:
    """
    判断文件是否为大文件（超过阈值）
    
    Args:
        file_size: 文件大小（字节）
        
    Returns:
        bool: 如果文件大于阈值则返回True
    """
    # 从配置中获取大文件阈值（MB）
    threshold_mb = config_manager.get('processing', 'large_file_threshold', 20)
    threshold_bytes = threshold_mb * 1024 * 1024
    return file_size > threshold_bytes


@rate_limiter.rate_limited_api_call
def process_local_pdf(file_path: Union[str, pathlib.Path], prompt: str) -> str:
    """
    处理本地 PDF 文件
    
    Args:
        file_path: PDF 文件路径
        prompt: 提示词
        
    Returns:
        str: Gemini API 的响应文本
    """
    file_path = pathlib.Path(file_path)
    file_size = get_file_size(file_path)
    
    logger.info(f"处理本地 PDF 文件: {file_path}, 大小: {file_size/1024/1024:.2f} MB")
    
    # 获取模型名称
    model_name = config_manager.get('api', 'model', 'gemini-2.5-flash')
    
    # 根据文件大小选择处理方式
    if is_large_file(file_size):
        logger.info(f"文件大于阈值，使用文件上传 API")
        try:
            sample_file = genai.upload_file(path=str(file_path))
            model = genai.GenerativeModel(model_name)
            response = model.generate_content([sample_file, prompt])
        except Exception as e:
            logger.error(f"处理大文件时出错: {e}")
            raise
    else:
        logger.info(f"文件小于阈值，直接发送文件内容")
        try:
            model = genai.GenerativeModel(model_name)
            response = model.generate_content(
                contents=[
                    {"mime_type": "application/pdf", "data": file_path.read_bytes()},
                    prompt
                ]
            )
        except Exception as e:
            logger.error(f"处理小文件时出错: {e}")
            raise
    
    logger.info(f"PDF 处理完成")
    return response.text


@rate_limiter.rate_limited_api_call
def process_url_pdf(url: str, prompt: str) -> str:
    """
    处理 URL 指向的 PDF 文件
    
    Args:
        url: PDF 文件的 URL
        prompt: 提示词
        
    Returns:
        str: Gemini API 的响应文本
    """
    logger.info(f"处理 URL PDF: {url}")
    
    # 创建临时文件
    with tempfile.NamedTemporaryFile(suffix='.pdf', delete=False) as temp_file:
        temp_path = temp_file.name
        
    try:
        # 下载 PDF 文件
        logger.info(f"下载 PDF 文件到临时位置: {temp_path}")
        with httpx.Client(timeout=config_manager.get('processing', 'timeout', 60)) as client:
            with open(temp_path, 'wb') as f:
                with client.stream('GET', url) as response:
                    response.raise_for_status()
                    total = int(response.headers.get('content-length', 0))
                    
                    # 使用 tqdm 显示下载进度
                    with tqdm(total=total, unit='B', unit_scale=True, desc="下载中") as pbar:
                        for chunk in response.iter_bytes():
                            if chunk:
                                f.write(chunk)
                                pbar.update(len(chunk))
        
        # 处理下载的 PDF 文件
        logger.info("PDF 下载完成，开始处理")
        return process_local_pdf(temp_path, prompt)
        
    except Exception as e:
        logger.error(f"处理 URL PDF 时出错: {e}")
        raise
    
    finally:
        # 清理临时文件
        logger.debug(f"清理临时文件: {temp_path}")
        if os.path.exists(temp_path):
            os.unlink(temp_path)


def read_prompt_from_file(prompt_file: Union[str, pathlib.Path]) -> str:
    """
    从文件中读取提示词
    
    Args:
        prompt_file: 提示词文件路径
        
    Returns:
        str: 提示词内容
    """
    try:
        with open(prompt_file, 'r', encoding='utf-8') as f:
            prompt = f.read().strip()
        logger.info(f"从文件加载提示词: {prompt_file}")
        return prompt
    except Exception as e:
        logger.error(f"读取提示词文件时出错: {e}")
        raise


def save_output(output: str, output_path: Union[str, pathlib.Path]) -> None:
    """
    保存输出到文件
    
    Args:
        output: 要保存的输出内容
        output_path: 输出文件路径
    """
    try:
        # 确保输出目录存在
        output_path = pathlib.Path(output_path)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(output)
        logger.info(f"输出已保存到: {output_path}")
    except Exception as e:
        logger.error(f"保存输出时出错: {e}")
        raise


def generate_output_path(input_path: Union[str, pathlib.Path], output_dir: Optional[str] = None) -> pathlib.Path:
    """
    根据输入路径生成输出路径
    
    Args:
        input_path: 输入文件路径或 URL
        output_dir: 输出目录，如果为 None 则使用配置中的默认目录
        
    Returns:
        Path: 输出文件路径
    """
    # 如果未指定输出目录，使用配置中的默认目录
    if output_dir is None:
        output_dir = config_manager.get_path('output_dir')
    else:
        output_dir = pathlib.Path(output_dir)
    
    # 确保输出目录存在
    output_dir.mkdir(parents=True, exist_ok=True)
    
    # 从输入路径中提取文件名
    if '://' in str(input_path):  # 如果是 URL
        # 从 URL 中提取文件名
        filename = str(input_path).split('/')[-1]
        if '?' in filename:  # 移除查询参数
            filename = filename.split('?')[0]
        if not filename.endswith('.pdf'):
            filename = f"url_pdf_{int(time.time())}"
    else:
        # 本地文件
        filename = pathlib.Path(input_path).stem
    
    # 添加时间戳和扩展名
    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    output_filename = f"{filename}_{timestamp}.txt"
    
    return output_dir / output_filename


def main():
    """主函数"""
    parser = argparse.ArgumentParser(description='PDF 处理工具 - 使用 Google Gemini API 处理 PDF 文件')
    
    # 输入参数组
    input_group = parser.add_mutually_exclusive_group(required=True)
    input_group.add_argument('--file', '-f', help='本地 PDF 文件路径')
    input_group.add_argument('--url', '-u', help='PDF 文件的 URL')
    
    # 提示词参数组
    prompt_group = parser.add_mutually_exclusive_group(required=True)
    prompt_group.add_argument('--prompt', '-p', help='处理 PDF 的提示词')
    prompt_group.add_argument('--prompt-file', '-pf', help='包含提示词的文件路径')
    
    # 输出参数
    parser.add_argument('--output', '-o', help='输出文件路径')
    parser.add_argument('--output-dir', '-od', help='输出目录路径')
    
    args = parser.parse_args()
    
    try:
        # 获取提示词
        if args.prompt:
            prompt = args.prompt
        else:
            prompt = read_prompt_from_file(args.prompt_file)
        
        # 处理 PDF
        if args.file:
            output = process_local_pdf(args.file, prompt)
            input_path = args.file
        else:
            output = process_url_pdf(args.url, prompt)
            input_path = args.url
        
        # 保存输出
        if args.output:
            save_output(output, args.output)
        else:
            output_path = generate_output_path(input_path, args.output_dir)
            save_output(output, output_path)
        
        print("处理完成！")
        
    except Exception as e:
        logger.error(f"处理过程中出错: {e}")
        print(f"错误: {e}", file=sys.stderr)
        sys.exit(1)


if __name__ == "__main__":
    main()
