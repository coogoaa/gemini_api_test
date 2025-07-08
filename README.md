# PDF 处理系统 - 基于 Google Gemini API

本系统是一个功能强大的 PDF 处理工具，利用 Google Gemini API 提供智能文档分析功能。它支持本地文件和在线 PDF 的处理，特别适合批量处理多个文档和使用不同提示词进行对比分析。

## 主要特性

- **多格式支持**：处理本地 PDF 文件和在线 PDF 链接
- **智能处理**：自动适应不同大小的文件，使用最优的 API 方法
- **提示词管理**：支持从文件读取提示词，便于管理和复用
- **批量处理**：支持从文件批量读取 URL 和提示词
- **频率控制**：内置 API 请求频率限制，避免触发限制
- **详细日志**：详细的运行日志，便于调试和跟踪
- **灵活输出**：可自定义输出目录和文件名，支持自动生成时间戳

## 安装

1. 克隆仓库：

```bash
git clone https://github.com/yourusername/pdf-processor.git
cd pdf-processor
```

2. 创建并激活虚拟环境（推荐）：

```bash
python3 -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
# .\venv\Scripts\activate  # Windows
```

3. 安装依赖：

```bash
pip install -r requirements.txt
```

4. 配置环境变量：

创建 `.env` 文件并添加您的 Gemini API 密钥：

```
GEMINI_API_KEY=您的API密钥
```

您可以从 [Google AI Studio](https://ai.google.dev/) 获取 Gemini API 密钥。

## 使用方法

### 基础用法

处理本地 PDF 文件：

```bash
python pdf_processor_enhanced.py --file 文档.pdf --prompt "总结这篇文档"
```

处理在线 PDF 文件：

```bash
python pdf_processor_enhanced.py --url https://example.com/document.pdf --prompt "提取关键点"
```

### 高级用法

从文件读取提示词：

```bash
python pdf_processor_enhanced.py --file 文档.pdf --prompt-file inputs/prompts/summary_prompt.txt
```

指定输出目录：

```bash
python pdf_processor_enhanced.py --file 文档.pdf --prompt "总结" --output-dir outputs/报告
```

指定输出文件名：

```bash
python pdf_processor_enhanced.py --file 文档.pdf --prompt "总结" --output 自定义输出.txt
```

### 批量处理功能

```bash
# 批量处理 URL 列表文件中的所有 PDF
python batch_processor.py --url-file inputs/urls/example_urls.txt --prompt-file inputs/prompts/detailed_analysis.txt --output-dir outputs/batch_results

# 直接提供提示词
python batch_processor.py --url-file inputs/urls/example_urls.txt --prompt "请分析这份 PDF 并提取关键信息" --output-dir outputs/batch_results

# 指定产品类型（用于组织输出目录）
python batch_processor.py --url-file inputs/urls/example_urls.txt --prompt-file inputs/prompts/detailed_analysis.txt --product-type "产品A" --output-dir outputs/batch_results

# 生成处理报告
python batch_processor.py --url-file inputs/urls/example_urls.txt --prompt-file inputs/prompts/detailed_analysis.txt --report-file outputs/reports/batch_report.md
```

### 多产品类型批量处理

```bash
# 使用产品配置文件进行多产品类型批量处理
python multi_product_processor.py --config config/products.yaml --prompt-file inputs/prompts/detailed_analysis.txt --output-dir outputs/multi_product_results

# 指定并行处理线程数
python multi_product_processor.py --config config/products.yaml --prompt-file inputs/prompts/detailed_analysis.txt --max-workers 2

# 生成总报告
python multi_product_processor.py --config config/products.yaml --prompt-file inputs/prompts/detailed_analysis.txt --report-file outputs/reports/multi_product_report.md
```

## 项目结构

```
.
├── config/                  # 配置文件目录
│   ├── config.yaml         # 主配置文件
│   └── logging_config.yaml # 日志配置文件
├── inputs/                 # 输入文件目录
│   ├── prompts/           # 提示词文件
│   └── urls/              # URL 列表文件
├── outputs/               # 输出文件目录
├── logs/                  # 日志文件目录
├── config_manager.py      # 配置管理模块
├── pdf_processor_enhanced.py # 增强版 PDF 处理器
├── rate_limiter.py        # API 频率控制模块
└── requirements.txt       # 项目依赖
```

## 配置说明

### 配置文件 (config/config.yaml)

```yaml
# API 配置
api:
  model: "gemini-2.5-flash"  # 使用的模型名称
  
# 请求频率限制
rate_limit:
  requests_per_minute: 10    # 每分钟最大请求数
  max_retries: 3             # 最大重试次数
  retry_delay: 5             # 重试延迟（秒）

# 默认路径配置
paths:
  output_dir: "outputs"      # 默认输出目录
  log_dir: "logs"            # 日志目录

# 处理配置
processing:
  timeout: 60                # API 请求超时时间（秒）
  large_file_threshold: 20   # 大文件阈值（MB）
```

## 开发指南

### 添加新的提示词模板

1. 在 `inputs/prompts/` 目录下创建新的提示词文件，例如 `extract_tables.txt`
2. 在文件中编写提示词内容
3. 使用 `--prompt-file` 参数指定提示词文件

### 批量处理文件

1. 将要处理的 URL 列表保存到 `inputs/urls/` 目录下的文本文件中
2. 创建提示词文件
3. 使用批处理脚本

## 限制

- Gemini API 最多支持 1,000 页的 PDF 文件
- 对于大于 20MB 的文件，将使用 File API（文件会存储 48 小时）
- File API 的最大文件大小为 50MB

## 许可证

本项目采用 MIT 许可证 - 详情请参阅 LICENSE 文件。
