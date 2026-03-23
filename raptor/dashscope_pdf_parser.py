import os
import re
import json
import requests
from urllib.parse import urlparse
from pathlib import Path
from typing import List, Dict, Optional, Tuple

# 假设 SilentDashScopeParse 和 ResultType 来自 dashscope 库
try:
    from dashscope.dataset import SilentDashScopeParse
    from dashscope.dataset.constants import ResultType
except ImportError:
    print("Warning: dashscope library not found. Please install it with 'pip install dashscope'")


class DashScopePDFParser:
    """
    使用 DashScope Parse 服务解析 PDF 文件，支持图片下载和保存
    """
    
    def __init__(self, api_key: Optional[str] = None, category_id: str = "default"):
        """
        初始化 DashScope PDF 解析器
        
        Args:
            api_key (str, optional): DashScope API Key. 如果不提供，将使用环境变量 DASHSCOPE_API_KEY
            category_id (str, optional): 百炼平台类目ID，默认为 "default"
        """
        self.api_key = api_key or os.environ.get("DASHSCOPE_API_KEY")
        if not self.api_key:
            raise ValueError("DashScope API Key 必须提供")
        
        self.category_id = category_id
        os.environ["DASHSCOPE_API_KEY"] = self.api_key
    
    def download_image(self, image_url: str, save_dir: str = "downloaded_images", 
                     filename: Optional[str] = None) -> Optional[str]:
        """
        下载图片并保存到本地
        
        Args:
            image_url (str): 图片的URL
            save_dir (str): 保存目录
            filename (str, optional): 自定义文件名
            
        Returns:
            str: 本地保存路径或 None
        """
        try:
            # 创建保存目录
            Path(save_dir).mkdir(parents=True, exist_ok=True)
            
            # 生成文件名
            if not filename:
                parsed = urlparse(image_url)
                original_name = os.path.basename(parsed.path)
                if not original_name or "." not in original_name:
                    # 如果URL中没有文件名，使用哈希生成
                    import hashlib
                    filename = hashlib.md5(image_url.encode()).hexdigest() + ".png"
                else:
                    filename = original_name
            else:
                # 确保扩展名正确
                if not filename.lower().endswith(('.png', '.jpg', '.jpeg', '.gif', '.webp')):
                    filename += ".png"
            
            save_path = os.path.join(save_dir, filename)
            
            # 如果文件已存在，跳过下载
            if os.path.exists(save_path):
                print(f"✅ 图片已存在: {save_path}")
                return save_path
            
            # 下载图片（添加headers避免部分网站反爬）
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36"
            }
            response = requests.get(image_url, headers=headers, timeout=30)
            response.raise_for_status()
            
            with open(save_path, "wb") as f:
                f.write(response.content)
            
            print(f"📥 已下载: {image_url} -> {save_path}")
            return save_path
        
        except Exception as e:
            print(f"❌ 图片下载失败 {image_url}: {e}")
            return None
    
    def parse_pdf(self, pdf_paths: List[str], save_images: bool = True, 
                 image_save_dir: str = "downloaded_images") -> Tuple[str, Dict[str, str]]:
        """
        解析PDF文件为Markdown，并可选保存其中的图片
        
        Args:
            pdf_paths (List[str]): PDF文件路径列表
            save_images (bool): 是否下载并保存图片
            image_save_dir (str): 图片保存目录
            
        Returns:
            Tuple[str, Dict[str, str]]: (markdown_content, saved_images_dict)
        """
        try:
            parse = SilentDashScopeParse(
                result_type=ResultType.DASHSCOPE_DOCMIND,
                category_id=self.category_id
            )
            documents = parse.load_data(file_path=pdf_paths)
            
            markdown_content = ""
            saved_images = {}  # 记录 {original_url: local_path}
            
            for doc in documents:
                doc_json = json.loads(json.loads(doc.text))
                for item in doc_json["layouts"]:
                    # 判断是否为图片（根据markdownContent中的图片标记）
                    image_match = re.search(r'\!\[.*?\]\((https?://[^\s\)]+\.(png|jpg|jpeg|gif|webp))\)', 
                                        item["markdownContent"], re.I)
                    
                    if image_match and save_images:
                        image_url = image_match.group(1)
                        # 下载图片
                        local_path = self.download_image(image_url, save_dir=image_save_dir)
                        if local_path:
                            saved_images[image_url] = local_path
                            # 替换markdown中的图片链接为本地路径（相对路径更便携）
                            rel_path = os.path.relpath(local_path, start=os.getcwd())
                            # 保持原alt文本，仅替换URL
                            new_img_markdown = item["markdownContent"].replace(image_url, rel_path)
                            markdown_content += new_img_markdown + "\n"
                        else:
                            # 下载失败，保留原始URL或降级使用text字段
                            markdown_content += item["markdownContent"] + "\n"
                    elif item["text"] in item["markdownContent"]:
                        markdown_content += item["markdownContent"]
                    else:
                        # 非图片内容，使用解析出的text（含OCR结果）
                        markdown_content += item["text"] + "\n"
            
            return markdown_content, saved_images
            
        except Exception as e:
            print(f"❌ PDF解析失败: {e}")
            raise
    
    def parse_pdf_to_file(self, pdf_paths: List[str], output_path: str, 
                         save_images: bool = True, 
                         image_save_dir: str = "downloaded_images") -> Dict[str, str]:
        """
        解析PDF文件并保存为Markdown文件
        
        Args:
            pdf_paths (List[str]): PDF文件路径列表
            output_path (str): 输出Markdown文件路径
            save_images (bool): 是否下载并保存图片
            image_save_dir (str): 图片保存目录
            
        Returns:
            Dict[str, str]: 保存的图片映射 {original_url: local_path}
        """
        markdown_content, saved_images = self.parse_pdf(
            pdf_paths, save_images=save_images, image_save_dir=image_save_dir
        )
        
        # 保存Markdown文件
        output_dir = os.path.dirname(output_path)
        if output_dir and not os.path.exists(output_dir):
            os.makedirs(output_dir)
        
        with open(output_path, 'w', encoding='utf-8') as f:
            f.write(markdown_content)
        
        print(f"✅ Markdown文件已保存: {output_path}")
        return saved_images


def parse_pdf_with_dashscope(pdf_paths: List[str], api_key: Optional[str] = None, 
                            category_id: str = "default", 
                            output_path: Optional[str] = None, 
                            save_images: bool = True, 
                            image_save_dir: str = "downloaded_images") -> Tuple[str, Dict[str, str]]:
    """
    便捷函数：使用DashScope解析PDF文件
    
    Args:
        pdf_paths (List[str]): PDF文件路径列表
        api_key (str, optional): DashScope API Key
        category_id (str, optional): 百炼平台类目ID
        output_path (str, optional): 输出Markdown文件路径
        save_images (bool, optional): 是否下载并保存图片
        image_save_dir (str, optional): 图片保存目录
        
    Returns:
        Tuple[str, Dict[str, str]]: (markdown_content, saved_images_dict)
    """
    parser = DashScopePDFParser(api_key=api_key, category_id=category_id)
    
    if output_path:
        saved_images = parser.parse_pdf_to_file(
            pdf_paths, output_path, save_images=save_images, image_save_dir=image_save_dir
        )
        # 重新读取文件内容以返回
        with open(output_path, 'r', encoding='utf-8') as f:
            markdown_content = f.read()
        return markdown_content, saved_images
    else:
        return parser.parse_pdf(
            pdf_paths, save_images=save_images, image_save_dir=image_save_dir
        )