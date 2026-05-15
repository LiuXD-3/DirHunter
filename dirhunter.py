import requests
import sys
import threading
from concurrent.futures import ThreadPoolExecutor, as_completed
from urllib.parse import urljoin
import argparse
import time
from datetime import datetime

# 禁止SSL警告 (测试时方便)
import urllib3
urllib3.disable_warnings(urllib3.exceptions.InsecureRequestWarning)

def parse_arguments():
    parser = argparse.ArgumentParser(description="DirHunter - 轻量级Web目录扫描器")
    parser.add_argument("-u", "--url", required=True, help="目标URL (例如: http://example.com)")
    parser.add_argument("-w", "--wordlist", required=True, help="字典文件路径")
    parser.add_argument("-t", "--threads", type=int, default=20, help="线程数 (默认: 20)")
    parser.add_argument("--delay", type=float, default=0, help="请求延迟(秒)")
    parser.add_argument("--timeout", type=int, default=5, help="请求超时(秒)")
    parser.add_argument("-o", "--output", help="输出结果文件")
    parser.add_argument("--filter-code", help="排除的状态码, 用逗号分隔 (如: 404,403)")
    parser.add_argument("--filter-size", help="排除的页面大小, 用逗号分隔 (如: 0,1000)")
    return parser.parse_args()

def load_wordlist(wordlist_path):
    """从文件加载字典，并去除空行和注释"""
    try:
        with open(wordlist_path, 'r', encoding='utf-8') as f:
            # 读取每一行，去除前后空白，过滤掉空行和以#开头的注释行
            words = [line.strip() for line in f if line.strip() and not line.startswith('#')]
        print(f"[+] 成功加载字典: {wordlist_path}, 共 {len(words)} 条记录")
        return words
    except Exception as e:
        print(f"[-] 加载字典失败: {e}")
        sys.exit(1)

def scan_path(url, path, session, args, results, lock):
    """扫描单个路径的核心函数"""
    # 拼接完整URL
    test_url = urljoin(url, path)
    # 跳过重复的斜杠
    if test_url.endswith('/') and path.endswith('/'):
        pass
    else:
        test_url = test_url.rstrip('/')
    
    try:
        start_time = time.time()
        # 发送请求，允许重定向，不验证SSL
        response = session.get(test_url, timeout=args.timeout, allow_redirects=True, verify=False)
        response_time = round((time.time() - start_time) * 1000) # 毫秒
        
        content_length = len(response.content)
        
        # 智能过滤逻辑
        should_filter = False
        if args.filter_code:
            exclude_codes = [code.strip() for code in args.filter_code.split(',')]
            if str(response.status_code) in exclude_codes:
                should_filter = True
        
        if args.filter_size:
            exclude_sizes = [int(sz.strip()) for sz in args.filter_size.split(',')]
            if content_length in exclude_sizes:
                should_filter = True
                
        # 常见的无效页面特征 (可自行扩展)
        if "not found" in response.text.lower() and response.status_code == 404:
            should_filter = True
            
        if not should_filter and response.status_code in [200, 201, 301, 302, 403, 401]:
            result_info = f"[{response.status_code}] {test_url} (Size: {content_length} | Time: {response_time}ms)"
            with lock:
                results.append(test_url)
                print(result_info)
                if args.output:
                    with open(args.output, 'a', encoding='utf-8') as f:
                        f.write(result_info + '\n')
    except requests.exceptions.Timeout:
        pass # 超时通常忽略
    except requests.exceptions.ConnectionError:
        pass # 连接错误忽略
    except Exception as e:
        # 可以打印其他意外错误用于调试
        # print(f"[-] 扫描 {test_url} 时出错: {e}")
        pass

def learn_404_pattern(url, session, args):
    """
    学习目标网站的404响应特征
    通过请求一个不存在的随机路径，获取基准响应
    """
    import random
    import string
    
    # 生成随机不存在的路径
    random_path = ''.join(random.choices(string.ascii_lowercase, k=16))
    test_url = urljoin(url, random_path)
    
    try:
        resp = session.get(test_url, timeout=args.timeout, verify=False)
        return {
            'status_code': resp.status_code,
            'content_length': len(resp.content),
            'content_hash': hash(resp.content[:500]),  # 前500字节的哈希
            'title': extract_title(resp.text)  # 需要实现提取标题的函数
        }
    except:
        return None

def is_valid_result(response, baseline):
    """
    判断响应是否为有效路径（非404/非重定向到首页）
    """
    if not baseline:
        return response.status_code in [200, 201, 301, 302, 403, 401]
    
    # 如果状态码相同但内容大小相同 -> 可能是统一404页面
    if response.status_code == baseline['status_code']:
        if abs(len(response.content) - baseline['content_length']) < 50:
            return False
        if hash(response.content[:500]) == baseline['content_hash']:
            return False
    
    # 检查是否重定向到首页
    if response.history:
        final_url = response.url
        if final_url.rstrip('/') == url.rstrip('/'):
            return False
    
    return True

def main():
    args = parse_arguments()
    target_url = args.url.rstrip('/')
    wordlist = load_wordlist(args.wordlist)
    
    print(f"[*] 目标: {target_url}")
    print(f"[*] 线程: {args.threads} | 延迟: {args.delay}s | 超时: {args.timeout}s")
    print(f"[*] 扫描开始时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    
    # 创建一个会话对象，可以复用TCP连接，提高效率
    session = requests.Session()
    # 设置默认请求头，模拟常见浏览器
    session.headers.update({
        'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/91.0.4472.124 Safari/537.36',
        'Accept': 'text/html,application/xhtml+xml,application/xml;q=0.9,image/webp,*/*;q=0.8',
        'Accept-Language': 'en-US,en;q=0.5',
        'Accept-Encoding': 'gzip, deflate',
        'Connection': 'keep-alive',
    })
    
    results = []
    lock = threading.Lock()
    
    # 使用线程池执行扫描
    with ThreadPoolExecutor(max_workers=args.threads) as executor:
        futures = {executor.submit(scan_path, target_url, path, session, args, results, lock): path for path in wordlist}
        
        # 进度显示
        completed = 0
        for future in as_completed(futures):
            completed += 1
            if completed % 50 == 0 or completed == len(wordlist):
                print(f"[*] 进度: {completed}/{len(wordlist)}", end='\r')
    
    # 扫描结束，输出汇总
    print(f"\n[*] 扫描结束时间: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
    print(f"[+] 共发现 {len(results)} 个有效路径")
    
    if args.output:
        print(f"[+] 结果已保存至: {args.output}")

if __name__ == "__main__":
    main()