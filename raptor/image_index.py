import os
import json
from typing import Dict, List, Optional, Any
from pathlib import Path


class ImageIndex:
    """
    图片索引管理类，用于跟踪PDF解析过程中保存的图片及其位置
    """
    
    def __init__(self, index_file: str = "image_index.json"):
        """
        初始化图片索引
        
        Args:
            index_file (str): 索引文件路径
        """
        self.index_file = index_file
        self.index: Dict[str, Any] = {
            "images": {},  # {image_id: {url, local_path, page, position, context}}
            "pdfs": {},    # {pdf_path: [image_ids]}
            "last_id": 0
        }
        
        # 加载现有索引
        self._load_index()
    
    def _load_index(self):
        """
        从文件加载索引
        """
        if os.path.exists(self.index_file):
            try:
                with open(self.index_file, 'r', encoding='utf-8') as f:
                    self.index = json.load(f)
                print(f"✅ 已加载图片索引: {self.index_file}")
            except Exception as e:
                print(f"❌ 加载索引失败: {e}")
    
    def _save_index(self):
        """
        保存索引到文件
        """
        try:
            output_dir = os.path.dirname(self.index_file)
            if output_dir and not os.path.exists(output_dir):
                os.makedirs(output_dir)
            
            with open(self.index_file, 'w', encoding='utf-8') as f:
                json.dump(self.index, f, ensure_ascii=False, indent=2)
        except Exception as e:
            print(f"❌ 保存索引失败: {e}")
    
    def add_image(self, pdf_path: str, image_url: str, local_path: str, 
                 page: Optional[int] = None, position: Optional[Dict] = None, 
                 context: Optional[str] = None) -> str:
        """
        添加图片到索引
        
        Args:
            pdf_path (str): PDF文件路径
            image_url (str): 原始图片URL
            local_path (str): 本地保存路径
            page (int, optional): 图片所在页码
            position (dict, optional): 图片在页面中的位置
            context (str, optional): 图片周围的上下文
            
        Returns:
            str: 图片ID
        """
        self.index["last_id"] += 1
        image_id = f"img_{self.index['last_id']}"
        
        # 添加图片信息
        self.index["images"][image_id] = {
            "url": image_url,
            "local_path": local_path,
            "pdf_path": pdf_path,
            "page": page,
            "position": position,
            "context": context
        }
        
        # 更新PDF到图片的映射
        if pdf_path not in self.index["pdfs"]:
            self.index["pdfs"][pdf_path] = []
        if image_id not in self.index["pdfs"][pdf_path]:
            self.index["pdfs"][pdf_path].append(image_id)
        
        # 保存索引
        self._save_index()
        return image_id
    
    def get_images_by_pdf(self, pdf_path: str) -> List[Dict[str, Any]]:
        """
        获取指定PDF的所有图片
        
        Args:
            pdf_path (str): PDF文件路径
            
        Returns:
            List[Dict]: 图片信息列表
        """
        image_ids = self.index.get("pdfs", {}).get(pdf_path, [])
        images = []
        for image_id in image_ids:
            if image_id in self.index.get("images", {}):
                images.append(self.index["images"][image_id])
        return images
    
    def get_image_by_id(self, image_id: str) -> Optional[Dict[str, Any]]:
        """
        根据图片ID获取图片信息
        
        Args:
            image_id (str): 图片ID
            
        Returns:
            Dict: 图片信息或None
        """
        return self.index.get("images", {}).get(image_id)
    
    def search_images_by_context(self, query: str, top_k: int = 5) -> List[Dict[str, Any]]:
        """
        根据上下文搜索图片
        
        Args:
            query (str): 搜索关键词
            top_k (int): 返回结果数量
            
        Returns:
            List[Dict]: 匹配的图片信息列表
        """
        matches = []
        for image_id, image_info in self.index.get("images", {}).items():
            context = image_info.get("context", "")
            if query.lower() in context.lower():
                matches.append(image_info)
        
        # 按相关性排序（简单实现：关键词出现次数）
        matches.sort(key=lambda x: x.get("context", "").lower().count(query.lower()), reverse=True)
        return matches[:top_k]
    
    def update_image_context(self, image_id: str, context: str):
        """
        更新图片的上下文信息
        
        Args:
            image_id (str): 图片ID
            context (str): 新的上下文
        """
        if image_id in self.index.get("images", {}):
            self.index["images"][image_id]["context"] = context
            self._save_index()
    
    def delete_image(self, image_id: str):
        """
        删除图片索引
        
        Args:
            image_id (str): 图片ID
        """
        if image_id in self.index.get("images", {}):
            pdf_path = self.index["images"][image_id].get("pdf_path")
            del self.index["images"][image_id]
            
            # 从PDF映射中删除
            if pdf_path and pdf_path in self.index.get("pdfs", {}):
                if image_id in self.index["pdfs"][pdf_path]:
                    self.index["pdfs"][pdf_path].remove(image_id)
            
            self._save_index()
    
    def clear(self):
        """
        清空索引
        """
        self.index = {
            "images": {},
            "pdfs": {},
            "last_id": 0
        }
        self._save_index()


class ImageRecallManager:
    """
    图片召回管理器，用于在问答过程中召回相关图片
    """
    
    def __init__(self, index_file: str = "image_index.json"):
        """
        初始化图片召回管理器
        
        Args:
            index_file (str): 索引文件路径
        """
        self.image_index = ImageIndex(index_file)
    
    def recall_images(self, query: str, pdf_path: Optional[str] = None, 
                     top_k: int = 3) -> List[Dict[str, Any]]:
        """
        召回与查询相关的图片
        
        Args:
            query (str): 查询文本
            pdf_path (str, optional): 限制在特定PDF中召回
            top_k (int): 返回结果数量
            
        Returns:
            List[Dict]: 召回的图片信息列表
        """
        if pdf_path:
            # 从特定PDF中召回
            images = self.image_index.get_images_by_pdf(pdf_path)
            # 简单的文本匹配
            relevant_images = []
            for img in images:
                context = img.get("context", "")
                if query.lower() in context.lower():
                    relevant_images.append(img)
            # 按相关性排序
            relevant_images.sort(key=lambda x: x.get("context", "").lower().count(query.lower()), reverse=True)
            return relevant_images[:top_k]
        else:
            # 全局搜索
            return self.image_index.search_images_by_context(query, top_k)
    
    def get_images_for_answer(self, answer: str, context: str, 
                            pdf_path: Optional[str] = None) -> List[Dict[str, Any]]:
        """
        为回答找到相关的图片
        
        Args:
            answer (str): 回答文本
            context (str): 上下文
            pdf_path (str, optional): 限制在特定PDF中
            
        Returns:
            List[Dict]: 相关图片信息列表
        """
        # 提取回答中的关键词
        keywords = self._extract_keywords(answer)
        
        # 收集相关图片
        relevant_images = []
        for keyword in keywords:
            images = self.recall_images(keyword, pdf_path, top_k=2)
            relevant_images.extend(images)
        
        # 去重
        seen = set()
        unique_images = []
        for img in relevant_images:
            img_id = img.get("local_path", "")
            if img_id not in seen:
                seen.add(img_id)
                unique_images.append(img)
        
        return unique_images[:3]  # 返回最多3张图片
    
    def _extract_keywords(self, text: str) -> List[str]:
        """
        简单的关键词提取
        
        Args:
            text (str): 文本
            
        Returns:
            List[str]: 关键词列表
        """
        # 简单实现：返回非停用词的词
        stop_words = set(["的", "了", "是", "在", "我", "有", "和", "就", "不", "人", "都", "一", "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着", "没有", "看", "好", "自己", "这"])
        
        # 简单分词
        words = text.split()
        keywords = []
        for word in words:
            # 过滤停用词和短词
            if word not in stop_words and len(word) > 1:
                keywords.append(word)
        
        return keywords[:5]  # 最多返回5个关键词