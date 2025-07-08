#!/usr/bin/env python
# -*- coding: utf-8 -*-

"""
PDF Processor using Google Gemini API
This script processes PDF files (local or from URLs) using Google's Gemini API
"""

import os
import io
import pathlib
import argparse
from typing import Union, Optional
import httpx
from dotenv import load_dotenv
import google.generativeai as genai

# Load environment variables from .env file
load_dotenv()

# Initialize the Gemini API client
API_KEY = os.getenv("GEMINI_API_KEY")
if not API_KEY:
    raise ValueError("GEMINI_API_KEY environment variable not set. Please set it in a .env file.")

genai.configure(api_key=API_KEY)

def is_url(path: str) -> bool:
    """Check if the provided path is a URL."""
    return path.startswith(("http://", "https://"))

def is_large_file(file_size: int) -> bool:
    """Check if the file is considered large (> 20MB)."""
    return file_size > 20 * 1024 * 1024  # 20MB in bytes

def get_file_size(file_path: Union[str, pathlib.Path]) -> int:
    """Get the size of a local file in bytes."""
    return os.path.getsize(file_path)

def get_url_file_size(url: str) -> int:
    """Get the size of a file from a URL in bytes."""
    response = httpx.head(url)
    content_length = response.headers.get("content-length")
    if content_length:
        return int(content_length)
    return 0  # If content-length is not provided, assume it's small

def process_local_pdf(file_path: Union[str, pathlib.Path], prompt: str) -> str:
    """Process a local PDF file using Gemini API."""
    file_path = pathlib.Path(file_path)
    file_size = get_file_size(file_path)
    
    if is_large_file(file_size):
        # For large files, use the File API
        sample_file = genai.upload_file(path=str(file_path))
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content([sample_file, prompt])
    else:
        # For smaller files, send directly
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(
            contents=[
                {"mime_type": "application/pdf", "data": file_path.read_bytes()},
                prompt
            ]
        )
    
    return response.text

def process_url_pdf(url: str, prompt: str) -> str:
    """Process a PDF from a URL using Gemini API."""
    # First, get the file size to determine which method to use
    try:
        file_size = get_url_file_size(url)
    except Exception:
        # If we can't determine the size, assume it might be large
        file_size = 21 * 1024 * 1024  # Just over 20MB
    
    # Get the PDF content
    doc_data = httpx.get(url).content
    
    if is_large_file(file_size):
        # For large files, use the File API
        doc_io = io.BytesIO(doc_data)
        temp_path = pathlib.Path("temp_pdf_file.pdf")
        temp_path.write_bytes(doc_data)
        sample_doc = genai.upload_file(path=str(temp_path))
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content([sample_doc, prompt])
        # 清理临时文件
        if temp_path.exists():
            temp_path.unlink()
    else:
        # For smaller files, send directly
        model = genai.GenerativeModel('gemini-2.5-flash')
        response = model.generate_content(
            contents=[
                {"mime_type": "application/pdf", "data": doc_data},
                prompt
            ]
        )
    
    return response.text

def process_pdf(pdf_source: str, prompt: str) -> str:
    """Process a PDF file from either a local path or URL."""
    if is_url(pdf_source):
        return process_url_pdf(pdf_source, prompt)
    else:
        return process_local_pdf(pdf_source, prompt)

def main():
    """Main function to handle command line arguments and process PDFs."""
    parser = argparse.ArgumentParser(description="Process PDF files using Google Gemini API")
    parser.add_argument("pdf_source", help="Path to local PDF file or URL of PDF")
    parser.add_argument("--prompt", "-p", default="Summarize this document", 
                        help="Prompt to send to Gemini API (default: 'Summarize this document')")
    parser.add_argument("--output", "-o", help="Output file to save the response (optional)")
    
    args = parser.parse_args()
    
    try:
        result = process_pdf(args.pdf_source, args.prompt)
        
        if args.output:
            with open(args.output, "w", encoding="utf-8") as f:
                f.write(result)
            print(f"Response saved to {args.output}")
        else:
            print(result)
            
    except Exception as e:
        print(f"Error processing PDF: {e}")

if __name__ == "__main__":
    main()
