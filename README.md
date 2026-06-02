# Nexus Info Agent

多源信息聚合与智能分析 Agent

## 启动方式
conda activate nexus
python run.py

浏览器: http://127.0.0.1:8000/static/index.html

## API
GET  /        健康检查
POST /fetch   手动抓取
GET  /articles  文章列表
GET  /articles/{id}  详情+相关
POST /feedback  反馈(like/dislike/click)
GET  /stats   统计
