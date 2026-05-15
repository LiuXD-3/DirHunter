# DirHunter - 轻量级Web目录扫描器

一个基于 Python 的多线程 Web 目录扫描工具，用于渗透测试中的信息收集阶段。

## 功能特性

- 🚀 多线程并发扫描（可配置线程数）
- 📝 支持自定义字典文件
- 🔍 智能响应过滤（状态码、页面大小、内容特征）
- 🎯 自动处理重定向
- ⏱️ 可配置请求超时和延迟
- 📄 结果导出到文件
- 🛡️ 支持自定义 User-Agent

## 安装

```bash
# 克隆项目
git clone https://github.com/LiuXD-3/DirHunter.git
cd DirHunter

# 安装依赖
pip install requests
使用方法
基本用法
bash
python dirhunter.py -u https://example.com -w wordlist.txt
常用参数
参数	说明	示例
-u	目标URL	-u https://example.com
-w	字典文件路径	-w common.txt
-t	线程数（默认20）	-t 30
-o	输出结果文件	-o result.txt
--timeout	请求超时（默认5秒）	--timeout 10
--delay	请求延迟（秒）	--delay 0.5
--filter-code	排除的状态码	--filter-code 404,403
--filter-size	排除的页面大小	--filter-size 0,1000
使用示例
bash
# 基础扫描
python dirhunter.py -u http://testphp.vulnweb.com/ -w common.txt -t 10

# 排除404状态码，保存结果
python dirhunter.py -u https://github.com/ -w common.txt -t 20 --filter-code 404 -o result.txt

# 扫描本地WAF服务
python dirhunter.py -u http://127.0.0.1:5000/ -w common.txt -t 10
运行示例
bash
python dirhunter.py -u https://github.com/ -w common.txt -t 5
输出：

text
[+] 成功加载字典: common.txt, 共 14 条记录
[*] 目标: https://github.com
[*] 线程: 5 | 延迟: 0s | 超时: 5s
[*] 扫描开始时间: 2026-05-15 10:54:17
[200] https://github.com/login (Size: 45480 | Time: 861ms)
[*] 进度: 14/14
[*] 扫描结束时间: 2026-05-15 10:54:33
[+] 共发现 1 个有效路径
项目结构
text
DirHunter/
├── dirhunter.py      # 主程序
├── common.txt        # 字典文件
├── README.md         # 说明文档
└── result.txt        # 扫描结果（自动生成）
技术栈
Python 3

requests 库

concurrent.futures（多线程）

与其他工具对比
功能	dirsearch	DirHunter
多线程扫描	✅	✅
自定义字典	✅	✅
状态码过滤	✅	✅
页面大小过滤	✅	✅
递归扫描	✅	❌（后续可扩展）
代理支持	✅	❌（后续可扩展）
测试验证
使用本项目扫描自己开发的 WAF 服务（simple-waf）：

bash
# 启动 WAF
python app.py

# 扫描测试
python dirhunter.py -u http://127.0.0.1:5000/ -w common.txt -t 20
结果：所有请求均被 WAF 拦截（返回 403），共发现 4690 个有效路径。

后续计划
支持递归扫描

支持代理列表

支持扩展名自动追加（-e 参数）

输出 JSON/HTML 格式报告

作者  刘贤达