import logging
import os
from typing import Optional

import pdfplumber

logging.basicConfig(format="%(asctime)s - %(message)s", level=logging.INFO)


class PDFParser:
    """
    PDF解析器，用于从PDF文件中提取文本内容
    """
    
    def __init__(self, pdf_path: str):
        """
        初始化PDF解析器
        
        Args:
            pdf_path (str): PDF文件路径
        """
        self.pdf_path = pdf_path
        
        if not os.path.exists(pdf_path):
            raise FileNotFoundError(f"PDF文件不存在: {pdf_path}")
        
        if not pdf_path.lower().endswith('.pdf'):
            raise ValueError("文件必须是PDF格式")
    
    def extract_text(self, page_range: Optional[tuple] = None) -> str:
        """
        从PDF中提取文本内容
        
        Args:
            page_range (tuple, optional): 页面范围 (start, end)，例如 (1, 5) 表示第1到第5页。
                                     如果为None，则提取所有页面。
        
        Returns:
            str: 提取的文本内容
        """
        text_content = []
        
        try:
            with pdfplumber.open(self.pdf_path) as pdf:
                total_pages = len(pdf.pages)
                logging.info(f"PDF文件总页数: {total_pages}")
                
                if page_range:
                    start_page, end_page = page_range
                    start_page = max(1, start_page)
                    end_page = min(total_pages, end_page)
                    pages_to_extract = pdf.pages[start_page-1:end_page]
                    logging.info(f"提取页面范围: {start_page} 到 {end_page}")
                else:
                    pages_to_extract = pdf.pages
                    logging.info("提取所有页面")
                
                for i, page in enumerate(pages_to_extract, start=1):
                    page_text = page.extract_text()
                    if page_text:
                        text_content.append(page_text)
                        logging.info(f"已提取第 {i} 页，字符数: {len(page_text)}")
                    else:
                        logging.warning(f"第 {i} 页没有文本内容")
            
            full_text = "\n\n".join(text_content)
            logging.info(f"PDF解析完成，总字符数: {len(full_text)}")
            return full_text
            
        except Exception as e:
            logging.error(f"PDF解析失败: {e}")
            raise
    
    def extract_text_to_file(self, output_path: str, page_range: Optional[tuple] = None) -> None:
        """
        从PDF中提取文本并保存到文件
        
        Args:
            output_path (str): 输出文本文件路径
            page_range (tuple, optional): 页面范围
        """
        text = self.extract_text(page_range)
        
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(text)
        
        logging.info(f"文本已保存到: {output_path}")
    
    def get_page_count(self) -> int:
        """
        获取PDF文件的总页数
        
        Returns:
            int: 总页数
        """
        with pdfplumber.open(self.pdf_path) as pdf:
            return len(pdf.pages)
    
    def get_page_text(self, page_num: int) -> str:
        """
        获取指定页面的文本内容
        
        Args:
            page_num (int): 页码（从1开始）
        
        Returns:
            str: 页面文本内容
        """
        with pdfplumber.open(self.pdf_path) as pdf:
            if page_num < 1 or page_num > len(pdf.pages):
                raise ValueError(f"页码超出范围: {page_num}")
            
            page = pdf.pages[page_num - 1]
            return page.extract_text() or ""


def parse_pdf_to_text(pdf_path: str, output_path: Optional[str] = None, 
                     page_range: Optional[tuple] = None) -> str:
    """
    便捷函数：解析PDF文件并返回文本
    
    Args:
        pdf_path (str): PDF文件路径
        output_path (str, optional): 如果提供，将文本保存到该路径
        page_range (tuple, optional): 页面范围
    
    Returns:
        str: 提取的文本内容
    """
    parser = PDFParser(pdf_path)
    text = parser.extract_text(page_range)
    
    if output_path:
        parser.extract_text_to_file(output_path, page_range)
    
    return text