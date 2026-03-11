# AI Duplicate Photo Cleaner

## 开发环境设置

```bash
# 创建虚拟环境
python -m venv venv
source venv/bin/activate  # Linux/Mac
# 或
venv\Scripts\activate  # Windows

# 安装依赖
pip install -r requirements.txt

# 运行测试
python photo_cleaner.py --help
```

## 项目结构

```
.
├── photo_cleaner.py    # 主程序
├── requirements.txt    # Python 依赖
├── README.md          # 项目说明
├── LICENSE            # MIT 许可证
└── .gitignore         # Git 忽略文件
```

## 贡献指南

1. Fork 项目
2. 创建功能分支 (`git checkout -b feature/amazing-feature`)
3. 提交更改 (`git commit -m 'Add amazing feature'`)
4. 推送到分支 (`git push origin feature/amazing-feature`)
5. 创建 Pull Request

## 待办事项

- [ ] 添加 GUI 界面
- [ ] 支持视频文件去重
- [ ] 集成云存储服务
- [ ] 添加更多 AI 模型选项
