import os
import re
import chardet
from bs4 import BeautifulSoup
import html2text


def detect_encoding(file_path):
    """
    自动检测文件编码
    """
    try:
        with open(file_path, 'rb') as file:
            raw_data = file.read()
            result = chardet.detect(raw_data)
            encoding = result['encoding']
            confidence = result['confidence']

            # 如果置信度较低或检测不到编码，默认使用gbk（中文常见编码）
            if encoding is None or confidence < 0.6:
                return 'gbk'
            return encoding.lower()
    except Exception as e:
        print(f"编码检测失败 {file_path}: {e}")
        return 'gbk'


def read_html_file(file_path):
    """
    读取HTML文件，自动处理编码问题
    """
    encodings_to_try = ['utf-8', 'gbk', 'gb2312', 'gb18030', 'big5', 'latin1']

    # 首先尝试自动检测编码
    detected_encoding = detect_encoding(file_path)
    if detected_encoding:
        encodings_to_try.insert(0, detected_encoding)

    for encoding in encodings_to_try:
        try:
            with open(file_path, 'r', encoding=encoding) as file:
                content = file.read()
                print(f"成功读取 {file_path}，使用编码: {encoding}")
                return content
        except UnicodeDecodeError:
            continue
        except Exception as e:
            print(f"读取文件失败 {file_path}，编码 {encoding}: {e}")
            continue

    # 如果所有编码都失败，尝试二进制读取并使用chardet
    try:
        with open(file_path, 'rb') as file:
            raw_content = file.read()
            encoding_result = chardet.detect(raw_content)
            detected_encoding = encoding_result['encoding']
            if detected_encoding:
                content = raw_content.decode(detected_encoding, errors='replace')
                print(f"使用备选方法读取 {file_path}，编码: {detected_encoding}")
                return content
    except Exception as e:
        print(f"备选读取方法也失败 {file_path}: {e}")

    return None


def html_to_text(html_content):
    """
    将HTML内容转换为纯文本
    """
    try:
        # 使用html2text库进行转换，保留基本的文本结构
        h = html2text.HTML2Text()
        h.ignore_links = False  # 可以选择是否忽略链接
        h.ignore_images = True  # 忽略图片
        h.ignore_tables = False  # 可以选择是否忽略表格
        h.body_width = 0  # 不限制行宽

        text_content = h.handle(html_content)
        return text_content
    except Exception as e:
        print(f"HTML转换错误: {e}")
        # 如果html2text失败，使用BeautifulSoup作为备选
        try:
            soup = BeautifulSoup(html_content, 'html.parser')
            # 移除脚本和样式元素
            for script in soup(["script", "style"]):
                script.decompose()
            text = soup.get_text()
            # 清理多余的空白字符
            lines = (line.strip() for line in text.splitlines())
            chunks = (phrase.strip() for line in lines for phrase in line.split("  "))
            text = ' '.join(chunk for chunk in chunks if chunk)
            return text
        except Exception as e2:
            print(f"备选转换方法也失败: {e2}")
            return ""


def convert_html_files(source_folder, target_folder):
    """
    递归转换指定文件夹中的所有HTML文件为TXT文件
    """
    # 确保目标文件夹存在
    if not os.path.exists(target_folder):
        os.makedirs(target_folder)
        print(f"创建目标文件夹: {target_folder}")

    converted_count = 0
    error_count = 0

    # 遍历源文件夹中的所有文件和子文件夹
    for root, dirs, files in os.walk(source_folder):
        for file in files:
            if file.lower().endswith('.html') or file.lower().endswith('.htm'):
                # 获取完整的文件路径
                html_file_path = os.path.join(root, file)

                # 计算相对路径，用于在目标文件夹中保持相同的目录结构
                relative_path = os.path.relpath(root, source_folder)
                if relative_path == '.':
                    target_subfolder = target_folder
                else:
                    target_subfolder = os.path.join(target_folder, relative_path)

                # 确保目标子文件夹存在
                if not os.path.exists(target_subfolder):
                    os.makedirs(target_subfolder)

                # 生成TXT文件名
                txt_filename = os.path.splitext(file)[0] + '.txt'
                txt_file_path = os.path.join(target_subfolder, txt_filename)

                try:
                    # 读取HTML文件（自动处理编码）
                    html_content = read_html_file(html_file_path)

                    if html_content is None:
                        print(f"无法读取文件: {html_file_path}")
                        error_count += 1
                        continue

                    # 转换为纯文本
                    text_content = html_to_text(html_content)

                    # 保存为TXT文件（使用UTF-8编码确保兼容性）
                    with open(txt_file_path, 'w', encoding='utf-8') as txt_file:
                        txt_file.write(text_content)

                    print(f"转换成功: {html_file_path} -> {txt_file_path}")
                    converted_count += 1

                except Exception as e:
                    print(f"转换失败: {html_file_path}, 错误: {e}")
                    error_count += 1

    print(f"\n转换完成!")
    print(f"成功转换: {converted_count} 个文件")
    print(f"转换失败: {error_count} 个文件")


def main():
    """
    主函数，获取用户输入并执行转换
    """
    print("HTML转TXT文件转换器")
    print("=" * 40)

    # 获取源文件夹路径
    source_folder = input("请输入包含HTML文件的源文件夹路径: ").strip()
    if not os.path.exists(source_folder):
        print("错误: 指定的源文件夹不存在!")
        return

    # 获取目标文件夹路径
    target_folder = input("请输入保存TXT文件的目标文件夹路径: ").strip()
    if not target_folder:
        print("错误: 目标文件夹路径不能为空!")
        return

    # 确认操作
    print(f"\n即将执行转换:")
    print(f"源文件夹: {source_folder}")
    print(f"目标文件夹: {target_folder}")
    confirm = input("是否继续? (y/n): ").strip().lower()

    if confirm in ['y', 'yes', '是']:
        convert_html_files(source_folder, target_folder)
    else:
        print("操作已取消")


if __name__ == "__main__":
    # 如果需要直接指定路径，可以取消注释下面的代码并修改路径
    # source_folder = "C:/path/to/your/html/folder"  # 修改为你的HTML文件夹路径
    # target_folder = "C:/path/to/your/txt/folder"   # 修改为你的TXT文件夹路径
    # convert_html_files(source_folder, target_folder)

    main()