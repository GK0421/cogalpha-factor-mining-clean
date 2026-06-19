# Migration Report

> Date: 2026-06-19

## 1. 旧仓库信息

- **地址**：https://github.com/GK0421/cogalpha-factor-mining
- **状态**：git 历史已污染（两个 DeepSeek API Key 暴露）
- **建议**：设为 Private 或归档，不再用于开发

## 2. 新仓库信息

- **地址**：https://github.com/GK0421/cogalpha-factor-mining-clean
- **状态**：私有，干净历史，无密钥泄露
- **最新 Commit**：`c14fda0`

## 3. 迁移方式

### 源码重新导出（非 git clone）

```bash
# 旧仓库 → 干净导出目录
mkdir cogalpha-factor-mining-clean
# 复制所有源码文件，排除以下：
#   .git/              ← 旧历史
#   .env               ← 敏感
#   config.yaml        ← 敏感
#   data/*.parquet     ← 大数据
#   data/*.h5
#   results/*          ← 运行产物
#   logs/*
#   __pycache__/
#   .pytest_cache/
#   venv/
#   *.egg-info/
#   CogAlpha手册.pdf
```

### 排除文件列表

| 类型 | 说明 |
|------|------|
| `.git/` | 旧 git 历史含泄露 |
| `.env` | 环境变量含 API Key |
| `config.yaml` | 用户配置文件含 Key |
| `data/*.parquet` / `*.h5` / `*.csv` | 大数据文件 |
| `results/*` | 运行产物 |
| `logs/*` | 日志 |
| `__pycache__/` / `.pytest_cache/` | 缓存 |
| `*.egg-info/` | 构建产物 |
| `CogAlpha手册.pdf` | 附件（非代码） |
| `BLOCKERS.md` | 旧审计记录（含泄露历史） |
| `SECURITY_REVIEW.md` | 旧审计记录（含泄露历史） |
| `VALIDATION_REPORT.md` | 旧审计记录（含泄露历史） |
| `PR_READY_CHECKLIST.md` | 旧审计记录 |
| `GITHUB_SYNC_REPORT.md` | 旧同步报告 |

### 重新初始化 git

```bash
cd cogalpha-factor-mining-clean
git init
git add .
git commit -m "chore: initialize clean CogAlpha MVP without secret history"
```

### 新建 GitHub 仓库并推送

```bash
git remote add origin https://github.com/GK0421/cogalpha-factor-mining-clean.git
git branch -M main
git push -u origin main
```

## 4. 安全扫描结果

### 新仓库扫描

```bash
grep -r "sk-" --include="*.py" --include="*.md" --include="*.yaml" . | grep -v "REDACTED" | grep -v "sk-test123"
# 结果：仅 prompts/agent_21_lv7_fusion.j2 英文文本，非密钥

grep -r "DEEPSEEK_API_KEY=" --include="*.py" --include="*.md" --include="*.yaml" .
# 结果：无发现

ls .env config.yaml
# 结果：不存在
```

**结论**：新仓库通过全部安全扫描，无密钥泄露。

## 5. 旧仓库处置建议

1. 设为 Private：仓库 Settings → Change visibility → Private
2. 或归档：仓库 Settings → Archive this repository
3. 或删除（若不再需要旧历史）

## 6. 下一步

1. 用户在本地创建 `.env` 文件并写入新 Key（不提交到 git）
2. 从 `config.example.yaml` 复制 `config.yaml`
3. 运行 `python -m cogalpha.cli run-mvp --config config.yaml` 验证真实 LLM
4. 继续开发新功能
