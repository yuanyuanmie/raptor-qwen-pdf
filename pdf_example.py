import os

# 设置 DashScope API Key
os.environ["DASHSCOPE_API_KEY"] = "your-dashscope-api-key"

from raptor import RetrievalAugmentation, PDFParser, QwenQAModel, QwenSummarizationModel, RetrievalAugmentationConfig


def example_pdf_to_raptor():
    """
    示例：从PDF文件中提取文本并使用RAPTOR进行问答
    """
    
    # PDF文件路径
    pdf_path = "demo/sample.pdf"
    
    # 1. 解析PDF文件
    print("开始解析PDF文件...")
    parser = PDFParser(pdf_path)
    
    # 获取PDF信息
    page_count = parser.get_page_count()
    print(f"PDF总页数: {page_count}")
    
    # 提取文本（可选：指定页面范围）
    # 例如：只提取前10页
    # text = parser.extract_text(page_range=(1, 10))
    
    # 提取所有页面
    text = parser.extract_text()
    print(f"提取完成，总字符数: {len(text)}")
    
    # 可选：将提取的文本保存到文件
    output_text_path = "demo/extracted_text.txt"
    parser.extract_text_to_file(output_text_path)
    print(f"文本已保存到: {output_text_path}")
    
    # 2. 使用RAPTOR处理提取的文本
    print("\n开始使用RAPTOR构建知识树...")
    
    # 创建Qwen模型
    qwen_qa = QwenQAModel(model="qwen3.5-plus")
    qwen_summarization = QwenSummarizationModel(model="qwen3.5-plus")
    
    # 创建配置
    config = RetrievalAugmentationConfig(
        qa_model=qwen_qa,
        summarization_model=qwen_summarization
    )
    
    # 初始化RAPTOR
    RA = RetrievalAugmentation(config=config)
    
    # 添加文档
    RA.add_documents(text)
    print("知识树构建完成")
    
    # 3. 问答
    print("\n开始问答...")
    questions = [
        "PDF文档的主要内容是什么？",
        "文档中提到了哪些重要概念？",
        "请总结文档的核心观点"
    ]
    
    for question in questions:
        answer = RA.answer_question(question=question)
        print(f"\n问题: {question}")
        print(f"答案: {answer}")
    
    # 4. 保存知识树
    save_path = "demo/pdf_raptor_tree"
    RA.save(save_path)
    print(f"\n知识树已保存到: {save_path}")


def example_pdf_with_page_range():
    """
    示例：处理PDF的特定页面范围
    """
    pdf_path = "demo/sample.pdf"
    
    # 创建PDF解析器
    parser = PDFParser(pdf_path)
    
    # 只提取第1-5页
    text = parser.extract_text(page_range=(1, 5))
    print(f"提取第1-5页，字符数: {len(text)}")
    
    # 保存到文件
    parser.extract_text_to_file("demo/pages_1_5.txt", page_range=(1, 5))
    
    return text


def example_parse_pdf_to_text():
    """
    示例：使用便捷函数直接解析PDF
    """
    from raptor import parse_pdf_to_text
    
    pdf_path = "demo/sample.pdf"
    
    # 解析PDF并直接获取文本
    text = parse_pdf_to_text(pdf_path)
    print(f"PDF文本长度: {len(text)}")
    
    # 解析PDF并保存到文件
    text = parse_pdf_to_text(pdf_path, output_path="demo/parsed_text.txt")
    print("文本已保存")


if __name__ == "__main__":
    # 运行主示例
    example_pdf_to_raptor()
    
    # 或者运行其他示例
    # example_pdf_with_page_range()
    # example_parse_pdf_to_text()