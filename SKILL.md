---
name: code-radar
description: |
  代码超精定位雷达 - 通过自然语言精准定位代码修改位置。
  触发词: "雷达定位" + 项目关键词 + 问题描述
  例如: "雷达定位 sub2api web界面增加弹窗" 或 "雷达定位 cli 看日志报错在哪里"
  
  功能:
  1. 模糊匹配项目名 (sub/sub2api 都匹配 sub2api)
  2. 自动检查本地索引,无则扫描生成
  3. 基于索引精准定位: 函数/文件/模块/依赖关系
  4. 直接输出修改方案,不重复全文扫描
  
  当用户需要精准定位代码修改位置、查找函数在哪、确定修改影响范围时使用。
---

# 代码雷达 (Code Radar)

## 核心能力

输入自然语言 → 精准定位代码 → 输出修改方案

## 触发格式

```
雷达定位 [项目关键词] [问题/需求描述]
```

**示例**:
- `雷达定位 sub2api web界面弹窗`
- `雷达定位 cli 报错 log`
- `雷达定位 sub 添加新API`

## 工作目录

- **技能目录**: `{workspace}\code-radar\`
- **索引仓库**: `{workspace}\code_indexes\{项目名}\`

## 执行流程

### Step 1: 解析用户输入

```
用户输入: "雷达定位 sub2api 在web界面增加弹窗"
提取:
  - 项目关键词: "sub2api"
  - 问题描述: "在web界面增加弹窗"
```

### Step 2: 模糊匹配项目

检查 `code_indexes/` 下所有已索引项目,进行模糊匹配:

```python
# 匹配逻辑
def fuzzy_match(keyword, projects):
    keyword_lower = keyword.lower()
    matches = []
    for proj in projects:
        proj_lower = proj.lower()
        # 完全包含 or 关键词包含项目名 or 项目名包含关键词
        if keyword_lower in proj_lower or proj_lower in keyword_lower:
            matches.append((proj, len(proj)))  # 优先返回最短匹配
    return sorted(matches, key=lambda x: x[1])[0][0] if matches else None
```

### Step 3: 检查/创建索引

```python
index_dir = f"{code_indexes}/{project_name}"

if os.path.exists(index_dir):
    print(f"✅ 使用已有索引: {index_dir}")
    load_index(index_dir)
else:
    print(f"📦 扫描新项目: {project_name}")
    # 调用 codemap 扫描
    run_codemap_scan(project_name, index_dir)
```

### Step 4: 基于索引搜索

根据问题类型,采用不同搜索策略:

| 问题类型 | 搜索策略 | 输出 |
|---------|---------|------|
| UI/弹窗/组件 | 搜索 popup/modal/dialog/vue/组件名 | 组件文件+修改方案 |
| API接口 | 搜索 endpoint/router/handler | API文件+参数说明 |
| 报错/异常 | 搜索 error/panic/日志关键词 | 错误处理+调用链 |
| 函数调用 | 搜索函数名+调用关系 | 函数位置+影响分析 |

### Step 5: 输出精准定位结果

```
🎯 精准定位结果

**项目**: sub2api
**模块**: frontend
**文件**: src/components/common/AnnouncementPopup.vue
**函数**: showNextPopup(), dismissPopup()

**修改方案**:
1. 在 stores/announcements.ts 的 popupQueue 中 push 新弹窗
2. 或在后端创建 announcement 记录

**涉及文件**:
- frontend/src/stores/announcements.ts (状态管理)
- backend/ent/announcement/ (数据模型)
```

## 索引目录结构

```
code_indexes/
└── {project_name}/
    ├── INDEX.md          # 总导航
    ├── MAP.md            # 模块依赖图
    ├── FUNCTIONS.md       # 函数清单 (按文件分组)
    ├── APIS.md           # API端点
    ├── ERRORS.md         # 错误码
    ├── TABLES.md         # 数据库表
    └── full_index.json   # 完整索引 (JSON格式,支持快速搜索)
```

## 搜索算法

### full_index.json 结构

```json
{
  "project": "sub2api",
  "modules": ["backend", "frontend", "tools"],
  "functions": [
    {
      "name": "showNextPopup",
      "file": "frontend/src/stores/announcements.ts",
      "calls": ["dismissPopup", "markAsRead"],
      "responsibility": "显示下一个弹窗"
    }
  ],
  "apis": [
    {"endpoint": "/api/announcements", "handler": "list"}
  ]
}
```

### 搜索优先级

1. **函数名精确匹配** - 搜索 `functions[].name`
2. **文件路径匹配** - 搜索 `functions[].file` 包含关键词
3. **调用关系匹配** - 搜索 `functions[].calls` 被调用函数
4. **语义相似匹配** - 如果以上都没有,使用 AI 语义匹配

## 常用项目快捷映射

如果用户说的项目名模糊,尝试以下映射:

```
sub      → sub2api
cli      → CLIProxyAPI  
api      → ai-api-platform (如果存在且非空)
gin      → gin-gonic/gin
```

## 注意事项

1. **索引过期**: 如果项目代码有重大更新,需要重新扫描
2. **新项目**: 没有索引的项目会自动扫描,可能需要几分钟
3. **模糊匹配优先短名称**: "sub" 匹配 "sub2api" 而不是其他包含 sub 的长名称
4. **结果要具体**: 输出必须包含具体文件路径和修改代码片段
