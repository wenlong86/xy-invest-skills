#!/usr/bin/env python3
"""
早间信息简报
触发时间：每日 08:15
输出渠道：QQ/飞书/QClaw

内容模块：
1. 宏观要闻：Bing搜索 × 2 → Agent筛选3~5条
2. AI动态：HackerNews Top5 + Bing搜索"AI投资" Top1
3. GitHub趋势：trending页面 Top6
4. Agent润色点评 → 推送消息

创建时间：2026-05-29
创建人：小龙 🦞
"""

import os
import sys
import json
import time
import requests
from datetime import datetime
from pathlib import Path
from typing import List, Dict, Optional
from bs4 import BeautifulSoup

# 添加项目根目录到Python路径
project_root = Path(__file__).parent.parent.parent
sys.path.insert(0, str(project_root))


class MorningBriefGenerator:
    """早间信息简报生成器"""
    
    def __init__(self):
        self.timestamp = datetime.now().strftime("%Y-%m-%d %H:%M")
        self.bing_api_key = os.getenv('BING_API_KEY', '')  # 需要配置环境变量
        self.bing_endpoint = os.getenv('BING_ENDPOINT', 'https://api.bing.microsoft.com/v7.0/search')
        
    def get_macro_news(self) -> List[Dict]:
        """
        获取宏观要闻
        方法：Bing搜索 × 2，Agent筛选3~5条
        """
        news_list = []
        
        # 搜索1：今日财经宏观要闻（取8条）
        try:
            if self.bing_api_key:
                headers = {'Ocp-Apim-Subscription-Key': self.bing_api_key}
                params = {
                    'q': '今日财经宏观要闻',
                    'count': 8,
                    'mkt': 'zh-CN'
                }
                resp = requests.get(self.bing_endpoint, headers=headers, params=params, timeout=10)
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get('webPages', {}).get('value', []):
                        news_list.append({
                            'title': item.get('name', ''),
                            'url': item.get('url', ''),
                            'source': 'Bing-财经宏观'
                        })
            else:
                print("⚠️ Bing API未配置，使用RSS源")
                # 降级：使用RSS源或其他免费新闻API
                # TODO: 后续集成其他数据源
        except Exception as e:
            print(f"宏观搜索1失败: {e}")
        
        # 搜索2：今日国际经济重要新闻（取5条）
        try:
            if self.bing_api_key:
                headers = {'Ocp-Apim-Subscription-Key': self.bing_api_key}
                params = {
                    'q': '今日国际经济重要新闻',
                    'count': 5,
                    'mkt': 'zh-CN'
                }
                resp = requests.get(self.bing_endpoint, headers=headers, params=params, timeout=10)
                if resp.status_code == 200:
                    data = resp.json()
                    for item in data.get('webPages', {}).get('value', []):
                        news_list.append({
                            'title': item.get('name', ''),
                            'url': item.get('url', ''),
                            'source': 'Bing-国际经济'
                        })
        except Exception as e:
            print(f"宏观搜索2失败: {e}")
        
        # Agent筛选：限政策/央行/美联储/贸易/地缘/重大事件，排除广告、娱乐
        filtered = self._filter_macro_news(news_list)
        
        return filtered[:5]
    
    def _filter_macro_news(self, news_list: List[Dict]) -> List[Dict]:
        """筛选宏观新闻（政策/央行/美联储/贸易/地缘/重大事件）"""
        keywords = ['政策', '央行', '美联储', '利率', '贸易', '关税', '地缘', '战争', 
                   '重大', '会议', '决议', 'GDP', '通胀', '就业', '经济']
        exclude = ['广告', '娱乐', '明星', '综艺', '游戏']
        
        filtered = []
        for news in news_list:
            title = news.get('title', '')
            # 包含关键词
            if any(kw in title for kw in keywords):
                # 排除广告娱乐
                if not any(ex in title for ex in exclude):
                    filtered.append(news)
        
        return filtered
    
    def get_ai_news(self) -> List[Dict]:
        """
        获取AI动态
        方法：HackerNews API → Top5 + Bing搜索"AI投资" → Top1
        """
        ai_news = []
        
        # 第1~5条：HackerNews热帖
        try:
            # 获取Top故事ID（取Top 30条）
            url = "https://hacker-news.firebaseio.com/v0/topstories.json"
            resp = requests.get(url, timeout=10)
            story_ids = resp.json()[:30]
            
            # AI筛选关键词
            ai_keywords = ['AI', 'LLM', 'GPT', 'Claude', 'Gemini', 'OpenAI', 'Anthropic', 
                          'DeepSeek', 'model', 'neural', 'transformer', 'agent', 'diffusion', 
                          'Llama', 'Mistral', 'reasoning', 'AGI', 'copilot', 'Qwen', 'Grok']
            
            ai_posts = []
            high_score_posts = []
            
            for story_id in story_ids:
                story_url = f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json"
                story_resp = requests.get(story_url, timeout=10)
                story = story_resp.json()
                
                if story:
                    title = story.get('title', '')
                    score = story.get('score', 0)
                    
                    # AI关键词筛选
                    if any(kw.lower() in title.lower() for kw in ai_keywords):
                        ai_posts.append({
                            'title': title,
                            'url': story.get('url', f"https://news.ycombinator.com/item?id={story_id}"),
                            'source': 'HackerNews',
                            'score': score
                        })
                    
                    # 高分兜底：score > 300
                    if score > 300:
                        high_score_posts.append({
                            'title': title,
                            'url': story.get('url', f"https://news.ycombinator.com/item?id={story_id}"),
                            'source': 'HackerNews',
                            'score': score
                        })
            
            # 合并：优先AI相关，补充高分
            seen = set()
            for post in ai_posts[:5]:
                if post['title'] not in seen:
                    ai_news.append(post)
                    seen.add(post['title'])
            
            for post in high_score_posts:
                if len(ai_news) >= 5:
                    break
                if post['title'] not in seen:
                    ai_news.append(post)
                    seen.add(post['title'])
            
            # 降级：若完全没有AI相关帖，改取HN综合热门Top6
            if not ai_news:
                for story_id in story_ids[:6]:
                    story_url = f"https://hacker-news.firebaseio.com/v0/item/{story_id}.json"
                    story_resp = requests.get(story_url, timeout=10)
                    story = story_resp.json()
                    if story:
                        ai_news.append({
                            'title': story.get('title', ''),
                            'url': story.get('url', f"https://news.ycombinator.com/item?id={story_id}"),
                            'source': 'HackerNews',
                            'score': story.get('score', 0)
                        })
        except Exception as e:
            print(f"HackerNews获取失败: {e}")
        
        # 第6条：AI投资专项
        try:
            if self.bing_api_key:
                headers = {'Ocp-Apim-Subscription-Key': self.bing_api_key}
                params = {
                    'q': 'AI人工智能 融资 投资 今日',
                    'count': 5,
                    'mkt': 'zh-CN'
                }
                resp = requests.get(self.bing_endpoint, headers=headers, params=params, timeout=10)
                if resp.status_code == 200:
                    data = resp.json()
                    items = data.get('webPages', {}).get('value', [])
                    if items:
                        # Agent选最重要的1条（简化：取第一条）
                        ai_news.append({
                            'title': f"💰 [AI投资] {items[0].get('name', '')}",
                            'url': items[0].get('url', ''),
                            'source': 'Bing-AI投资',
                            'score': 0
                        })
        except Exception as e:
            print(f"AI投资搜索失败: {e}")
        
        return ai_news
    
    def get_github_trending(self) -> List[Dict]:
        """
        获取GitHub趋势
        方法：爬取 trending 页面 → Top6
        """
        trending = []
        
        try:
            url = "https://github.com/trending"
            headers = {
                'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36'
            }
            resp = requests.get(url, headers=headers, timeout=15)
            
            # 降级处理：若返回登录跳转，解析return_to参数
            if 'return_to' in resp.url:
                # 解析真实的trending URL
                from urllib.parse import urlparse, parse_qs
                parsed = urlparse(resp.url)
                params = parse_qs(parsed.query)
                if 'return_to' in params:
                    real_url = params['return_to'][0]
                    resp = requests.get(real_url, headers=headers, timeout=15)
            
            soup = BeautifulSoup(resp.text, 'html.parser')
            
            # 解析trending仓库
            articles = soup.select('article.Box-row')[:6]
            
            for article in articles:
                repo_elem = article.select_one('h2 a')
                if repo_elem:
                    repo_name = repo_elem.get('href', '').strip('/')
                    
                    # 总星数和今日新增
                    stars_elem = article.select_one('span.d-inline-block.float-sm-right')
                    if stars_elem:
                        stars_text = stars_elem.get_text(strip=True)
                        # 解析格式如 "45,123 stars today"
                        import re
                        stars_match = re.search(r'([\d,]+)\s*stars?', stars_text)
                        today_match = re.search(r'([\d,]+)\s*stars?\s*today', stars_text)
                        total_stars = stars_match.group(1) if stars_match else '0'
                        today_stars = today_match.group(1) if today_match else '0'
                    else:
                        total_stars = '0'
                        today_stars = '0'
                    
                    # 编程语言
                    lang_elem = article.select_one('span[itemprop="programmingLanguage"]')
                    language = lang_elem.get_text(strip=True) if lang_elem else ''
                    
                    # 项目描述
                    desc_elem = article.select_one('p.col-9')
                    description = desc_elem.get_text(strip=True)[:50] if desc_elem else ''
                    
                    trending.append({
                        'repo': repo_name,
                        'url': f"https://github.com/{repo_name}",
                        'total_stars': total_stars,
                        'today_stars': today_stars,
                        'language': language,
                        'description': description
                    })
        except Exception as e:
            print(f"GitHub trending获取失败: {e}")
        
        return trending
    
    def generate_brief(self, macro_news: List, ai_news: List, github_trending: List) -> str:
        """生成简报文本"""
        brief = f"📰 早间信息简报 | {self.timestamp}\n"
        brief += "=" * 50 + "\n\n"
        
        # 板块1：宏观要闻
        brief += "🌏 宏观要闻\n"
        brief += "-" * 30 + "\n"
        if macro_news:
            for news in macro_news:
                # 30字内核心信息
                title = news['title'][:30] + ('...' if len(news['title']) > 30 else '')
                brief += f"📌 {title}\n"
        else:
            brief += "暂无宏观要闻\n"
        brief += "\n"
        
        # 板块2：AI动态
        brief += "🤖 AI动态\n"
        brief += "-" * 30 + "\n"
        if ai_news:
            for i, news in enumerate(ai_news, 1):
                title = news.get('title', '')
                if news.get('source') == 'HackerNews':
                    brief += f"{i}. 🔥 {title}\n"
                    if news.get('score'):
                        brief += f"   热度: {news['score']} points\n"
                else:
                    # AI投资专项
                    brief += f"{i}. {title}\n"
        else:
            brief += "暂无AI动态\n"
        brief += "\n"
        
        # 板块3：GitHub趋势
        brief += "💻 GitHub趋势\n"
        brief += "-" * 30 + "\n"
        if github_trending:
            for repo in github_trending:
                brief += f"[{repo['repo']}]({repo['url']}) "
                brief += f"⭐{repo['total_stars']}(+{repo['today_stars']})"
                if repo['language']:
                    brief += f" [{repo['language']}]"
                if repo['description']:
                    brief += f" — {repo['description']}"
                brief += "\n"
        else:
            brief += "暂无GitHub趋势\n"
        
        brief += "\n" + "=" * 50 + "\n"
        brief += "💡 小龙点评：关注宏观政策动向，把握AI技术趋势，学习优秀开源项目。\n"
        
        return brief
    
    def run(self) -> str:
        """执行完整流程"""
        print("=" * 50)
        print("📰 早间信息简报生成器启动")
        print("=" * 50)
        
        # 1. 获取宏观要闻
        print("\n🌏 获取宏观要闻...")
        macro_news = self.get_macro_news()
        print(f"  获取到 {len(macro_news)} 条")
        
        # 2. 获取AI动态
        print("\n🤖 获取AI动态...")
        ai_news = self.get_ai_news()
        print(f"  获取到 {len(ai_news)} 条")
        
        # 3. 获取GitHub趋势
        print("\n💻 获取GitHub趋势...")
        github_trending = self.get_github_trending()
        print(f"  获取到 {len(github_trending)} 个仓库")
        
        # 4. 生成简报
        print("\n✨ 生成简报...")
        brief = self.generate_brief(macro_news, ai_news, github_trending)
        
        print("\n✅ 早间简报生成完成")
        print("=" * 50)
        
        return brief


def main():
    """主函数"""
    generator = MorningBriefGenerator()
    brief = generator.run()
    print(brief)


if __name__ == "__main__":
    main()
