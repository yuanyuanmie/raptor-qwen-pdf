import os
import json
from typing import Any
from raptor import RetrievalAugmentation, QwenQAModel, QwenSummarizationModel
from raptor.dashscope_pdf_parser import DashScopePDFParser, parse_pdf_with_dashscope
from raptor.image_index import ImageRecallManager


# 设置 API Key
os.environ["DASHSCOPE_API_KEY"] = "sk-71ba72887ac04afc80627fd7eb9d4f15"


def example_dashscope_pdf_to_raptor():
    """
    示例：使用 DashScope Parse 解析 PDF 并使用 RAPTOR 进行问答
    """
    
    # PDF文件路径
    pdf_path = ["demo/sample.pdf"]
    category_id = "default"  # 建议修改为自定义的类目ID
    
    # 1. 解析PDF文件（使用DashScope）
    print("开始解析PDF文件...")
    
    # 解析PDF并保存图片
    markdown_content, saved_images = parse_pdf_with_dashscope(
        pdf_paths=pdf_path,
        category_id=category_id,
        save_images=True,
        image_save_dir="demo/images"
    )
    
    print(f"PDF解析完成，提取文本长度: {len(markdown_content)}")
    print(f"保存的图片数量: {len(saved_images)}")
    
    # 保存解析结果
    with open("demo/parsed_pdf.md", "w", encoding="utf-8") as f:
        f.write(markdown_content)
    print("解析结果已保存到: demo/parsed_pdf.md")
    
    # 2. 使用RAPTOR处理提取的文本
    print("\n开始使用RAPTOR构建知识树...")
    
    # 创建Qwen模型
    qwen_qa = QwenQAModel(model="qwen3.5-plus")
    qwen_summarization = QwenSummarizationModel(model="qwen3.5-plus")
    
    # 初始化RAPTOR
    RA = RetrievalAugmentation()
    
    # 添加文档
    RA.add_documents(markdown_content)
    print("知识树构建完成")
    
    # 3. 问答
    print("\n开始问答...")
    questions = [
        "PDF文档的主要内容是什么？",
        "文档中提到了哪些重要概念？",
        "请总结文档的核心观点"
    ]
    
    # 初始化图片召回管理器
    image_recall = ImageRecallManager("demo/image_index.json")
    
    for question in questions:
        answer = RA.answer_question(question=question)
        print(f"\n问题: {question}")
        print(f"答案: {answer}")
        
        # 召回相关图片
        images = image_recall.recall_images(question, pdf_path[0], top_k=2)
        if images:
            print("\n相关图片:")
            for i, img in enumerate[Dict[str, Any]](images):
                print(f"  {i+1}. {img['local_path']} (页码: {img.get('page', '未知')})")
    
    # 4. 保存知识树
    save_path = "demo/pdf_raptor_tree"
    RA.save(save_path)
    print(f"\n知识树已保存到: {save_path}")


def example_pdf_with_images():
    """
    示例：处理包含图片的PDF文件
    """
    pdf_path = ["demo/sample_with_images.pdf"]
    category_id = "default"
    
    # 解析PDF，保存图片
    parser = DashScopePDFParser(category_id=category_id)
    markdown_content, saved_images = parser.parse_pdf(
        pdf_paths=pdf_path,
        save_images=True,
        image_save_dir="demo/images"
    )
    
    print(f"解析完成，保存了 {len(saved_images)} 张图片")
    
    # 保存解析结果
    parser.parse_pdf_to_file(
        pdf_paths=pdf_path,
        output_path="demo/parsed_with_images.md",
        save_images=True,
        image_save_dir="demo/images"
    )
    
    # 初始化图片索引
    from raptor.image_index import ImageIndex
    index = ImageIndex("demo/image_index.json")
    
    # 手动添加图片到索引（实际使用时可以在解析过程中自动添加）
    for url, local_path in saved_images.items():
        index.add_image(
            pdf_path=pdf_path[0],
            image_url=url,
            local_path=local_path,
            page=None,  # 实际使用时可以从解析结果中获取
            context="图片上下文信息"
        )
    
    print("图片索引已创建")


def example_image_recall():
    """
    示例：图片召回功能
    """
    # 初始化图片召回管理器
    image_recall = ImageRecallManager("demo/image_index.json")
    
    # 测试召回
    query = "数据分析"
    images = image_recall.recall_images(query, top_k=3)
    
    print(f"关于 '{query}' 的相关图片:")
    for i, img in enumerate(images):
        print(f"  {i+1}. {img['local_path']}")
        if img.get("context"):
            print(f"     上下文: {img['context'][:50]}...")


if __name__ == "__main__":
    # 运行主示例
    example_dashscope_pdf_to_raptor()
    
    # 或者运行其他示例
    # example_pdf_with_images()
    # example_image_recall()