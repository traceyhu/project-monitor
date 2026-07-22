import requests
import json
import re
from datetime import datetime
import os

# ====================== 配置区 无需修改URL，仅后续填入密钥 ======================
# 全部监控网页清单（已完整录入你提供的23个申报通知页面）
MONITOR_URLS = [
    "https://www.hbskw.com/tzgg/index.html",
    "https://kjj.wuhan.gov.cn/wmfw/tzgg/tzgg_18371/",
    "http://hbwh.wenming.cn/gzyd/",
    "https://www.cast.org.cn/zk/index.html#tzgg",
    "http://shkx.hubu.edu.cn/index/tzgg.htm",
    "https://kjc.hbc.edu.cn/tzgg.htm",
    "https://www.scuec.edu.cn/kfy/index.htm",
    "https://kyc.wbu.edu.cn/545/list.htm",
    "http://skc.ccnu.edu.cn/info/1012/4083.htm",
    "https://kjc.cug.edu.cn/tzgg1/rwsk.htm",
    "https://ssroff.whu.edu.cn/info/1181/73171.htm",
    "https://kyc.wru.edu.cn/index/tzgg.htm",
    "https://kyc.hbue.edu.cn/2905/list.htm",
    "https://www.tech.net.cn/news/list/101.html",
    "https://www.cjgz.edu.cn/xsxx.htm",
    "https://zsc.zzlgxy.net/l/1155000001.shtml",
    "https://rwskc.sdust.edu.cn/tzgg.htm",
    "https://kyc.sdws.edu.cn/322/list.htm",
    "https://jrmy.wzbc.edu.cn/Col/Col528/Index.aspx",
    "https://jwc.ntit.edu.cn/379/list.htm",
    "https://www.zjbc.edu.cn/35/list2.htm"
]

# 从GitHub仓库Secrets读取密钥（不要直接写在这里明文）
PUSHPLUS_TOKEN = os.getenv("PUSH_TOKEN")
LLM_API_KEY = os.getenv("LLM_KEY")

# DeepSeek大模型接口地址
LLM_URL = "https://api.deepseek.com/v1/chat/completions"
# ======================================================================================


def fetch_page_content(url):
    """抓取单个网页内容，兼容国内政府/高校网站"""
    headers = {
        "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36"
    }
    try:
        resp = requests.get(url, headers=headers, timeout=15)
        resp.encoding = resp.apparent_encoding
        return f"\n========== 页面地址：{url} ==========\n{resp.text}"
    except Exception as e:
        return f"\n========== 页面地址：{url} 抓取失败 ==========\n错误信息：{str(e)}"


def main():
    # 1. 读取历史存档（昨日全部页面内容）
    history_file = "history.txt"
    history_content = ""
    if os.path.exists(history_file):
        with open(history_file, "r", encoding="utf-8") as f:
            history_content = f.read()

    # 2. 批量抓取所有监控网页
    all_content = ""
    for link in MONITOR_URLS:
        all_content += fetch_page_content(link)

    # 3. AI对比提示词
    prompt = f"""
【任务说明】
1. 输入分为两部分：今日所有网页原文、昨日历史存档内容。
2. 筛选内容：只提取 课题申报、社科基金、科技项目、专项征集、项目通知 相关公告；过滤培训、招聘、招标、会议、过期通知等无关内容。
3. 每条有效申报公告提取完整信息：
   ① 通知完整标题
   ② 申报起止时间/截止日期
   ③ 发布主管单位（学校/厅局/协会）
   ④ 公告原始网页链接
   ⑤ 申报核心要求简要概括
4. 新旧对比：把今日提取到的全部申报公告和昨日存档对比，找出**全新未出现**的申报通知。
5. 固定输出两种格式，严格区分，不要多余话术：
格式A（存在新增申报通知）：
【今日新增项目申报通知】
1. 标题：XXX
   申报周期：XXX
   发布单位：XXX
   公告链接：XXX
   申报要点：XXX

格式B（无任何新增申报通知）：
今日无新项目申报通知

## 今日网页原文：
{all_content}

## 昨日历史存档：
{history_content}
"""

    # 4. 调用DeepSeek免费大模型
    llm_headers = {
        "Authorization": f"Bearer {LLM_API_KEY}",
        "Content-Type": "application/json"
    }
    llm_payload = {
        "model": "deepseek-chat",
        "messages": [{"role": "user", "content": prompt}],
        "temperature": 0.1
    }
    ai_response = requests.post(LLM_URL, headers=llm_headers, json=llm_payload)
    ai_result = ai_response.json()["choices"][0]["message"]["content"]

    # 5. PushPlus微信推送（无论有无更新都推送日报）
    push_data = {
        "token": PUSHPLUS_TOKEN,
        "title": "每日课题申报监控日报",
        "content": ai_result,
        "template": "markdown"
    }
    requests.post("https://www.pushplus.plus/send", json=push_data)

    # 6. 更新历史存档，保存今日全部网页内容作为明日对比基准
    with open(history_file, "w", encoding="utf-8") as f:
        f.write(all_content)


if __name__ == "__main__":
    main()
