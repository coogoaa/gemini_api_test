https://s3-ap-southeast-2.amazonaws.com/greensketch/datasheets/panels/DMEGC_Solar_DM375M6-60HBW.pdf

```bash
python pdf_processor.py 路径/到/您的/文件.pdf
```

处理来自 URL 的 PDF 文件：

```bash
python pdf_processor.py https://example.com/document.pdf
```
---
python pdf_processor.py 您的文件路径.pdf --prompt "您的提示词"

python pdf_processor.py https://example.com/document.pdf --prompt "您的提示词"

python pdf_processor.py https://s3-ap-southeast-2.amazonaws.com/greensketch/datasheets/panels/DMEGC_Solar_DM375M6-60HBW.pdf --prompt "提取本文档中的所有表格"

python pdf_processor.py https://s3-ap-southeast-2.amazonaws.com/greensketch/datasheets/panels/DMEGC_Solar_DM375M6-60HBW.pdf --prompt "这个文档是什么型号什么产品"

python3 pdf_processor_enhanced.py --url https://example.com/sample.pdf --prompt "请总结这份PDF文档的主要内容"


# 基本用法
python batch_processor.py --url-file inputs/urls/example_urls.txt --prompt-file inputs/prompts/detailed_analysis.txt

# 指定产品类型和输出目录
python batch_processor.py --url-file inputs/urls/example_urls.txt --prompt-file inputs/prompts/detailed_analysis.txt --product-type "产品A" --output-dir outputs/batch_results


# 使用产品配置文件
python multi_product_processor.py --config config/products.yaml --prompt-file inputs/prompts/detailed_analysis.txt
