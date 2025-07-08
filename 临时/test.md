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