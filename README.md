# Code Radar - AI超精代码定位工具

**代码雷达** - 通过自然语言精准定位代码修改位置。

## 功能特性

- 🎯 **精准定位**: 输入自然语言，快速定位到具体函数/文件/模块
- 🔍 **模糊匹配**: 支持项目名模糊匹配 (sub/sub2api → sub2api)
- 📦 **索引复用**: 一次扫描，多次使用，无需重复生成
- 🌐 **多语言支持**: Go, Python, JavaScript, TypeScript, Vue
- 💾 **本地存储**: 索引存放在本地，保护代码隐私

## 快速开始

### 触发词

```
雷达定位 [项目关键词] [问题描述]
```

### 示例

```bash
雷达定位 sub2api 登录页添加背景图
雷达定位 sub popup弹窗
雷达定位 cli API接口
```

## 工作流程

```
用户: "雷达定位 sub2api web界面弹窗"
  ↓
1. 模糊匹配项目名 → 找到 sub2api
2. 检查本地索引是否存在
3. ✅ 存在 → 直接搜索索引
4. ❌ 不存在 → 自动克隆+扫描+生成索引
5. 精准定位 → 输出修改方案
```

## 目录结构

```
code-radar/
├── SKILL.md                    # OpenClaw Skill说明
├── scripts/
│   ├── radar_scan.py           # 扫描脚本
│   └── radar_search.py         # 搜索脚本
└── README.md
```

## 索引仓库结构

索引存放在 `code_indexes/` 目录（需手动创建）:

```
code_indexes/
└── {项目名}/
    ├── full_index.json    # 完整索引
    ├── INDEX.md          # 总导航
    ├── FUNCTIONS.md     # 函数清单
    ├── APIS.md          # API端点
    └── ERRORS.md        # 错误码
```

## 手动运行

```bash
# 扫描项目
python scripts/radar_scan.py https://github.com/user/repo.git

# 搜索索引
python scripts/radar_search.py <项目关键词> <搜索内容>
```

## 技术栈

- Python 3.8+
- Git
- 正则表达式（代码解析）

## License

MIT
